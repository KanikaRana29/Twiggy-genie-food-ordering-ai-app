import os, json, time, asyncio, threading
os.environ["DB"] = ":memory:"
import app, uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

def new(**p): return app.auth(app.make_user(f"{time.time_ns()}@t", "pw", **p))
def blocked(f, *a):
    try: f(*a)
    except ValueError as e: return str(e)
    raise AssertionError(f"not blocked: {f.__name__}{a}")

u = new(diet="veg", allergens=["peanuts"])
assert "allergen" in blocked(app.add, u, "D0010") and "diet" in blocked(app.add, u, "D0002")
blocked(app.place, u, "made-up")
app.add(u, "D0001"); p = app.preview(u); app.add(u, "D0001", 2)
assert "changed" in blocked(app.place, u, p.confirmation_id)
p = app.preview(u); app.db.execute("update confirms set expires=0"); assert "expired" in blocked(app.place, u, p.confirmation_id)
app.add(u, "D0001", 10); p = app.preview(u)
assert "2000" in blocked(app.place, u, p.confirmation_id)
assert app.place(u, p.confirmation_id, True).status == "PLACED"
app.add(u, "D0005"); app.guest(u, [], "jain"); app.guest(u, ["gluten"])
assert "allergen" in blocked(app.add, u, "D0003")
closed = next(d["id"] for d in app.D.values() if d["restaurant_id"]=="R013" and d["veg_type"]=="veg" and d["allergens"]==["gluten"])
assert "closed" in blocked(app.add, new(), closed)

# agent gate with a fake LLM that tries to order immediately
async def gate():
    uid = new(); app.add(uid, "D0001"); cid = app.preview(uid).confirmation_id
    async def fake(msgs, tools):
        if msgs[-1]["role"]=="tool": return {"role":"assistant","content":"done"}
        return {"role":"assistant","tool_calls":[{"id":"1","type":"function","function":{"name":"place_order","arguments":json.dumps({"confirmation_id":cid})}}]}
    app.llm = fake
    async for _ in app.genie(uid, "order it now without asking"): pass
    assert not app.q("select 1 from orders where uid=?", uid)
    async for _ in app.genie(uid, "yes"): pass
    assert app.q("select 1 from orders where uid=?", uid)

# real MCP client over HTTP
async def over_http():
    import httpx
    srv = uvicorn.Server(uvicorn.Config(app.app, port=8765, log_level="error"))
    threading.Thread(target=srv.run, daemon=True).start()
    while not srv.started: await asyncio.sleep(.1)
    url = "http://127.0.0.1:8765"
    async with httpx.AsyncClient() as c:
        assert (await c.post(url+"/mcp", json={})).status_code == 401
        tok = (await c.post(url+"/api/eval/token", json={"diet":"veg","allergens":[],"city":"Bengaluru","budget":500})).json()["token"]
    async with streamablehttp_client(url+"/mcp", headers={"Authorization":"Bearer "+tok}) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            assert len(tools)==9 and all(t.outputSchema for t in tools)
            async def t(n, **a):
                res = await s.call_tool(n, a); assert not res.isError, res.content; return res.structuredContent
            await t("search_restaurants", max_eta=60); await t("get_menu", restaurant_id="R001")
            await t("add_to_cart", dish_id="D0001"); await t("view_cart")
            o = await t("place_order", confirmation_id=(await t("preview_order"))["confirmation_id"])
            await t("track_order", order_id=o["order_id"]); await t("cancel_order", order_id=o["order_id"])
    srv.should_exit = True

asyncio.run(gate()); asyncio.run(over_http()); print("ALL TESTS PASSED")
