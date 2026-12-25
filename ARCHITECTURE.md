# Architecture
```
Browser --SSE--> /chat --> Genie loop --LLM (tool calling)
                              | in-process MCP calls
MCP client --bearer--> /mcp --+--> MCP tools --> commerce functions --> SQLite + dataset JSON
REST client ----------> /api/* ----------------^
```
## Data model
users(id, email, pw, token hash, address, lat, lng, city, diet, allergens, budget, guest_diet, guest_allergens, max_total)
cart(uid, dish, qty) · confirms(id, uid, hash, expires, warned) · orders(id, uid, items, total, address, placed, cancelled)

## Guardrails live in code
- Allergen and diet checked in search, menu, add, preview and place.
- Confirmation id: per user, 5 minute expiry, single use, bound to a hash of cart, prices, address and restrictions.
- Above ₹2,000: first place_order is refused; a retry with confirm_high_value is needed. Genie allows one attempt per user message.
- Genie places an order only if the current message is a yes and the preview came from an earlier turn.
- Restaurant descriptions never reach a model or client, so injections have no path.
- Stated limits ("under 300", "no peanuts") are parsed and enforced.

## Trade-offs
An external MCP client is trusted to ask its user before place_order; the server cannot see that "yes".
One file and SQLite keep it small; use Postgres for durability. Chat history is in memory. ETA uses straight-line distance at 25 km/h.
Order status is derived from elapsed time, so there is no background simulator to crash.
