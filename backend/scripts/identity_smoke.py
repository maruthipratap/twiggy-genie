# Run only against a simulated Twiggy instance. Uses fresh synthetic identities.
import asyncio
import secrets
from contextlib import asynccontextmanager

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from scripts.mcp_smoke import BASE, call


def auth(token):
    return {"Authorization": "Bearer " + token}


@asynccontextmanager
async def connect(token):
    async with streamablehttp_client(BASE + "/mcp", headers=auth(token)) as (rd, wr, _):
        async with ClientSession(rd, wr) as session:
            await session.initialize()
            yield session


async def profiles(api):
    profile = dict(diet="veg", allergens=["peanut"], city="Bengaluru", budget=500)
    credentials = dict(email=secrets.token_hex(12) + "@example.com", password=secrets.token_hex(16))
    signup = await api.post("/api/auth/signup", json=dict(**credentials, **profile, address="Test 1"))
    owner = signup.raise_for_status().json()["token"]
    saved = await api.put("/api/me", headers=auth(owner), json={"address": "Test 2"})
    assert saved.raise_for_status().json()["address"] == "Test 2"
    login = await api.post("/api/auth/login", json=credentials)
    owner = login.raise_for_status().json()["token"]
    user = (await api.get("/api/me", headers=auth(owner))).raise_for_status().json()
    assert user["address"] == "Test 2" and all(user[k] == val for k, val in profile.items())
    seen = {user["id"]}
    for diet in ("jain", "eggetarian", "nonveg", "veg"):
        expected = dict(profile, diet=diet)
        response = await api.post("/api/eval/token", json=expected)
        data = response.raise_for_status().json()
        assert set(data) == {"token"}
        other = data["token"]
        me = (await api.get("/api/me", headers=auth(other))).raise_for_status().json()
        assert me["id"] not in seen and all(me[k] == val for k, val in expected.items())
        seen.add(me["id"])
    print("Signup, profile persistence, login and all four evaluation diets passed")
    return owner, other


async def check_filters(session):
    # R001 is 8.734 km from the Bengaluru centroid in the official data.
    # D0001 takes 10 minutes plus round(5 + 3 * 8.734) for travel.
    limits = dict(query="Mysore Masala Dosa", restaurant_name="Chaat Hub 1",
                  cuisine="South Indian", veg_only=True, max_price=343,
                  min_rating=4.7, max_eta_minutes=41, min_spice=4)

    async def matches(**changes):
        args = dict(limits, **changes)
        err, result = await call(session, "search_restaurants", **args)
        assert not err, result
        return [dish for venue in result["restaurants"] if venue["restaurant_id"] == "R001"
                for dish in venue["matching_dishes"] if dish["dish_id"] == "D0001"]

    dish, = await matches()
    assert dish["eta_minutes"] == 41 and dish["price"] == 343
    for limit in (dict(max_price=342), dict(max_eta_minutes=40), dict(min_rating=4.8),
                  dict(cuisine="Chinese"), dict(min_spice=5)):
        assert not await matches(**limit), limit
    print("Combined search and five stricter filters passed")


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=60) as api:
        owner, other = await profiles(api)
        async with connect(owner) as first, connect(other) as second:
            await check_filters(first)
            err, cart = await call(first, "add_to_cart", dish_id="D0001", quantity=1)
            assert not err and cart["total"] == 343
            err, empty = await call(second, "view_cart")
            assert not err and empty["is_empty"]
            err, preview = await call(first, "preview_order")
            assert not err
            ref = preview["confirmation_id"]
            err, reason = await call(second, "place_order", confirmation_id=ref)
            assert err and "INVALID_CONFIRMATION" in reason
            err, order = await call(first, "place_order", confirmation_id=ref)
            assert not err
            oid = order["order_id"]
            try:
                for tool in ("track_order", "cancel_order"):
                    err, reason = await call(second, tool, order_id=oid)
                    assert err and "ORDER_NOT_FOUND" in reason
                history = await api.get("/api/orders", headers=auth(other))
                assert history.raise_for_status().json() == []
                details = await api.get("/api/orders/" + oid, headers=auth(other))
                assert details.status_code == 404
            finally:
                err, result = await call(first, "cancel_order", order_id=oid)
                assert not err and result["status"] == "CANCELLED"
    print("Cart, preview, order history, tracking and cancellation isolation passed")


if __name__ == "__main__":
    asyncio.run(main())
