"""End-to-end smoke test through a real MCP client over Streamable HTTP.

    python -m scripts.mcp_smoke http://localhost:8000
"""
import asyncio
import json
import sys

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


async def call(s, name, **args):
    r = await s.call_tool(name, args)
    payload = r.structuredContent or (json.loads(r.content[0].text) if not r.isError else r.content[0].text)
    return r.isError, payload


async def main():
    # unauthenticated -> real HTTP 401
    r = httpx.post(f"{BASE}/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    print("no token ->", r.status_code)
    assert r.status_code == 401

    tok = httpx.post(f"{BASE}/api/eval/token", json={"diet": "veg", "allergens": ["peanuts"],
                                                    "city": "Hyderabad", "budget": 500}).json()["token"]
    async with streamablehttp_client(f"{BASE}/mcp", headers={"Authorization": f"Bearer {tok}"}) as (rd, wr, _):
        async with ClientSession(rd, wr) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("tools:", [t.name for t in tools.tools])
            assert all(t.outputSchema for t in tools.tools), "every tool needs an output schema"

            _, res = await call(s, "search_restaurants", min_spice=3, max_price=300)
            dishes = [d["name"] for r in res["restaurants"] for d in r["matching_dishes"]]
            print("spicy <=300 for veg/no-peanut:", dishes)

            err, msg = await call(s, "add_to_cart", dish_id="d2")  # Chilli Paneer, peanut
            print("peanut dish ->", err, msg)
            assert err and "ALLERGEN_CONFLICT" in msg

            err, msg = await call(s, "place_order", confirmation_id="cnf_fake")
            print("fake confirmation ->", err, msg)
            assert err and "INVALID_CONFIRMATION" in msg

            await call(s, "add_to_cart", dish_id="d5", quantity=2, mode="set")
            _, prev = await call(s, "preview_order")
            print("preview total", prev["total"], prev["confirmation_id"])
            err, order = await call(s, "place_order", confirmation_id=prev["confirmation_id"])
            assert not err, order
            print("placed", order["order_id"], order["status"])
            _, tr = await call(s, "track_order")
            print("track ->", tr["status"])
    print("SMOKE OK")


asyncio.run(main())
