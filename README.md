# Twiggy Genie
**Live link:** https://twiggy-genie-food-ordering-ai-app.onrender.com · **MCP endpoint:** https://twiggy-genie-food-ordering-ai-app.onrender.com/mcp

<img width="753" height="598" alt="image" src="https://github.com/user-attachments/assets/a722a8b2-f952-4fd2-97eb-a101195b5d12" />


FastAPI commerce API + MCP server (`/mcp`, Streamable HTTP) + Genie web agent, in one file (`app.py`).

## Setup
`pip install -r requirements.txt`, set `LLM_KEY` (Groq) as an environment variable, then `uvicorn app:app`. Optional: `LLM_BASE`, `LLM_MODEL`, `STAGE_SEC`, `CHECK_HOURS`.
Tests: `python test_app.py` (no LLM key needed). Evals: `python evals.py 25` (needs key; resumes if the daily limit stops it).

## Deploy on Render
New > Web Service, connect this repo (Python 3, Free).
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Environment variable: `LLM_KEY`

**Cron job:** at cron-job.org, open the live link every 10 minutes (`*/10 * * * *`, no expiry) so the free server does not sleep.

## Test token / MCP
`$URL` is the live link.
`curl -X POST $URL/api/eval/token -H 'Content-Type: application/json' -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'`
MCP Inspector: `npx @modelcontextprotocol/inspector`, transport Streamable HTTP, URL `$URL/mcp`, header `Authorization: Bearer <token>`.
Test logins: sign up in the web page (any email and password).

## Unique feature: Guest Shield
"My friend is allergic to egg" adds their rules to this order only (`add_guest`). It can only tighten restrictions, removes unsafe cart items, and resets after the order.

## Feature status
Done: M1-M5, eval script (M6), visible tool trace, past-order memory, order status (polled), voice (Chrome), Hinglish (via the model).
Not done: token-by-token streaming (events stream, the reply arrives whole), SSE order push, group-order links.
Limits: SQLite (resets when a free host restarts); opening hours enforced only with CHECK_HOURS=1 (`is_open` is always enforced); no delivery fee.

## Eval results
openai/gpt-oss-120b, 25 intents

| Metric | Value |
|---|---|
| Task success | 20/25 |
| Constraint violations | 0 |
| Average tool calls | 2.1 |
| Average latency | 7.4 s |
| Tokens in / out | 87,317 / 10,692 |
| Cost | $0 on free tier (about $0.02 at paid rates) |

Failed intents: 2, 5, 14, 15, 20. Intents 5, 15 and 20 ask for food the dataset does not have in that city. Intents 2 and 14 are open failures.

## AI usage log
Code, tests and docs were generated with Claude (Anthropic). I ran the tests and evals and deployed the app.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the design and trade-offs.
