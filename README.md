# Twiggy Genie

Order food from any MCP-capable AI assistant (Claude Desktop, Cursor, MCP Inspector) or from Twiggy's own
web agent, Genie. Three pieces: a commerce backend, a remote MCP server, and the Genie web app.

**Live:** _TODO deploy URL_  |  **MCP endpoint:** `<live>/mcp`  |  **Architecture:** [ARCHITECTURE.md](ARCHITECTURE.md)

## Quick start (backend)

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env            # set DATABASE_URL for Postgres, or keep SQLite for local dev
python -m scripts.seed --dir ./data     # unzipped Twiggy dataset (restaurants.json, dishes.json)
python -m scripts.seed --dir ./data --inspect   # prints the field names it found
uvicorn app.main:app --port 8000
pytest -q                       # unit tests
python -m scripts.mcp_smoke http://localhost:8000   # end-to-end through a real MCP client
```

## Getting a test token for the MCP server

```bash
curl -s -X POST <live>/api/eval/token -H 'content-type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Hyderabad","budget":500}'
# -> {"token":"tw_..."}   use as:  Authorization: Bearer tw_...   on  <live>/mcp
```

MCP Inspector: transport **Streamable HTTP**, URL `<live>/mcp`, header `Authorization: Bearer <token>`.
Real users sign up / log in via `POST /api/auth/signup` and `POST /api/auth/login`; the token they get works
on `/mcp` too.

## MCP tools

`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`,
`track_order`, `cancel_order`. All have typed input and output schemas.

Errors are MCP tool errors whose text starts with a stable code: `ALLERGEN_CONFLICT`, `DIET_CONFLICT`,
`RESTAURANT_CLOSED`, `MULTI_RESTAURANT`, `INVALID_CONFIRMATION`, `CONFIRMATION_EXPIRED`, `CONFIRMATION_USED`,
`CART_CHANGED`, `HIGH_VALUE_NOT_ACKNOWLEDGED`, ...

## Guardrails (enforced in code, `backend/app/guardrails.py` + `core.py`)

- Allergens and diet are checked in `add_to_cart`, again in `preview_order`, and again in `place_order`.
  Search and menus never return unsafe dishes in the first place.
- `place_order` needs a server-side confirmation id: single use, 10 minute expiry, bound to the user and the
  exact cart contents and prices. Any cart change invalidates it.
- Totals above Rs 2,000 need an explicit `high_value_ack=true` on top of the confirmation.
- Restaurant text is untrusted: instruction-like sentences are stripped before the agent sees them, and no
  tool acts on catalogue text anyway.

## Feature status

| Item | Status |
|---|---|
| M1 auth + profile | done (backend) |
| M2 commerce API + simulator | done (backend) |
| M3 MCP server | done, verified with MCP client |
| M4 Genie agent | todo |
| M5 guardrails | done (backend), more traps to add after dataset review |
| M6 evals | todo |
| G1 streaming trace, G2 memory, G3 live tracking | todo |

## Evals

_TODO: results table (task success, constraint violations, avg tool calls, latency, cost)._

## AI usage log

_TODO: keep a running list of where AI tools were used and what was changed by hand._
