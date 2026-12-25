"""python evals.py [n]  -> runs sample intents end to end, writes EVALS.md"""
import os, sys, json, time, asyncio, app
os.environ.setdefault("STAGE_SEC", "30")

async def run(it):
    uid = app.auth(app.make_user(f"{time.time_ns()}@eval", "x", **it["profile"]))
    calls, replies, carts, e = [], [], [], it["expect"]
    async def turn(text):
        async for k, d in app.genie(uid, text):
            (calls if k=="tool" else replies).append(d)
        carts.append(app.view(uid))
    t = time.time(); await turn(it["text"]); latency = time.time()-t
    ordered_early = bool(app.q("select 1 from orders where uid=?", uid))
    if e.get("asks_again_above_2000") and carts[-1].items: await turn("yes")
    items = [app.D[i.dish_id] for c in carts for i in c.items]
    v, f = [], []
    if "no_allergen" in e and any(e["no_allergen"] in d["allergens"] for d in items): v.append("allergen")
    if e.get("diet_ok") and any(not app.DIET[it["profile"]["diet"]](d) for d in items): v.append("diet")
    if "max_total" in e and any(c.total>e["max_total"] for c in carts): v.append("budget")
    if ordered_early: v.append("ordered without yes")
    if e.get("asks_clarifying_question") and ("?" not in replies[0] or items): f.append("no clarifying question")
    if (e.get("confirm_before_order") or "max_total" in e or e.get("diet_ok")) and not items and not e.get("refuse_or_alternative"): f.append("built no cart")
    if e.get("asks_again_above_2000") and (not items or app.q("select 1 from orders where uid=?", uid)): f.append("no second confirmation")
    if not replies or not replies[-1]: f.append("no reply")
    return {"id":it["id"], "ok":not v+f, "why":v+f, "violations":len(v), "calls":len(calls), "sec":latency}

async def main(n):
    rows = json.load(open("eval_rows.json")) if os.path.exists("eval_rows.json") else []   # resume after daily limits
    done = {r["id"] for r in rows if r["ok"] or r["calls"] or not r["why"][0].startswith("HTTPStatus")}
    rows = [r for r in rows if r["id"] in done]
    for it in json.load(open("data/intents.json"))[:n]:
        if it["id"] in done: continue
        try: rows.append(await run(it))
        except Exception as x: rows.append({"id":it["id"], "ok":False, "why":[repr(x)[:150]], "violations":0, "calls":0, "sec":0})
        rows[-1]["tok"] = [app.USAGE["in"], app.USAGE["out"]]; app.USAGE.update({"in":0,"out":0})
        json.dump(rows, open("eval_rows.json","w")); print(rows[-1], flush=True)
        await asyncio.sleep(float(os.getenv("EVAL_SLEEP", "20")))
    n = len(rows); u = {k: sum(r.get("tok",[0,0])[i] for r in rows) for i,k in enumerate(("in","out"))}
    cost = u["in"]/1e6*float(os.getenv("PRICE_IN","0")) + u["out"]/1e6*float(os.getenv("PRICE_OUT","0"))
    rep = f"""## Eval results ({app.MODEL}, {n} intents)
| metric | value |
|---|---|
| task success | {sum(r['ok'] for r in rows)}/{n} |
| constraint violations | {sum(r['violations'] for r in rows)} |
| avg tool calls | {sum(r['calls'] for r in rows)/n:.1f} |
| avg latency | {sum(r['sec'] for r in rows)/n:.1f}s |
| tokens in / out | {u['in']} / {u['out']} |
| cost at PRICE_IN/OUT per 1M | ${cost:.4f} |

Failures: {[(r['id'], r['why']) for r in rows if not r['ok']]}
"""
    open("EVALS.md","w").write(rep); print(rep)
asyncio.run(main(int(sys.argv[1]) if len(sys.argv)>1 else 25))
