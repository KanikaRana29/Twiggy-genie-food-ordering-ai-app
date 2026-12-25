# Twiggy Genie
FastAPI commerce API + MCP server (`/mcp`, Streamable HTTP) + Genie web agent, in one file (`app.py`).

## Setup
`pip install -r requirements.txt`, set the variables in `.env.example` as environment variables, then `uvicorn app:app`.
Tests: `python test_app.py` (no LLM key needed). Evals: `python evals.py 25` (needs key; resumes if the daily limit stops it).

## Test token / MCP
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
Run `python evals.py 25` and paste EVALS.md here.

## AI usage log
Code and docs first drafted with Claude (Anthropic). Add your own changes here.
