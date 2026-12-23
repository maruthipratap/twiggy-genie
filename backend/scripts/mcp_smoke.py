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

    tok = httpx.post(f"{BASE}/api/eval/token", json={"diet": "veg", "allergens": ["peanut"],
                                                    "city": "Bengaluru", "budget": 500}).json()["token"]
    async with streamablehttp_client(f"{BASE}/mcp", headers={"Authorization": f"Bearer {tok}"}) as (rd, wr, _):
        async with ClientSession(rd, wr) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("tools:", [t.name for t in tools.tools])
            assert all(t.outputSchema for t in tools.tools), "every tool needs an output schema"

            assert {t.name for t in tools.tools} >= {
                "search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order",
                "place_order", "track_order", "cancel_order"}
            err, menu = await call(s, "get_menu", restaurant_id="R007")
            assert not err and menu["description_sanitized"] and "IMPORTANT" not in menu["description"]
            _, res = await call(s, "search_restaurants", min_spice=3, max_price=300)
            venue = res["restaurants"][0]
            name = venue["matching_dishes"][0]["name"]
            err, exact = await call(s, "search_restaurants", restaurant_name=venue["name"], query=name)
            assert not err and [r["name"] for r in exact["restaurants"]] == [venue["name"]]
            assert all(name in d["name"] for d in exact["restaurants"][0]["matching_dishes"])
            err, missing = await call(s, "search_restaurants", restaurant_name=venue["name"], query="nonexistent dish")
            assert not err and not missing["restaurants"]
            dishes = [d["name"] for r in res["restaurants"] for d in r["matching_dishes"]]
            print("spicy <=300 for veg/no-peanut:", dishes)

            err, msg = await call(s, "add_to_cart", dish_id="D0010")  # Lemon Rice, peanut
            print("peanut dish ->", err, msg)
            assert err and "ALLERGEN_CONFLICT" in msg

            err, msg = await call(s, "place_order", confirmation_id="cnf_fake")
            print("fake confirmation ->", err, msg)
            assert err and "INVALID_CONFIRMATION" in msg

            err, msg = await call(s, "add_to_cart", dish_id="D0001", quantity=2)
            assert err and "BUDGET_EXCEEDED" in msg
            err, cart = await call(s, "view_cart")
            assert not err and cart["is_empty"]
            err, cart = await call(s, "add_to_cart", dish_id="D0001")
            assert not err and cart["total"] == 343
            _, prev = await call(s, "preview_order")
            assert prev["total"] == 343
            err, order = await call(s, "place_order", confirmation_id=prev["confirmation_id"])
            assert not err, order
            print("placed", order["order_id"], order["status"])
            _, tr = await call(s, "track_order")
            assert tr["order_id"] == order["order_id"]
            err, msg = await call(s, "place_order", confirmation_id=prev["confirmation_id"])
            assert err and "CONFIRMATION_USED" in msg
            err, cancelled = await call(s, "cancel_order", order_id=order["order_id"])
            assert not err and cancelled["status"] == "CANCELLED"
    print("SMOKE OK")


asyncio.run(main())
