"""Isolated demo server only. Creates test accounts and one simulated order."""

import concurrent.futures
import sys

import httpx

base = sys.argv[1].rstrip("/")
c = httpx.Client(base_url=base + "/api/", timeout=30)


def profile(diet):
    r = c.post(
        "eval/token",
        json=dict(diet=diet, allergens=["peanut"], city="Bengaluru", budget=5000),
    ).json()
    assert set(r) == {"token"}
    h = {"Authorization": "Bearer " + r["token"]}
    assert c.get("me", headers=h).json()["diet"] == diet
    return h


h, b, *_ = map(profile, ["veg", "jain", "eggetarian", "nonveg"])


def check(path, **body):
    return c.post(path, json=body, headers=h).raise_for_status().json()


assert check("cart/items", dish_id="D0001", quantity=6)["total"] == 2058
assert c.get("cart", headers=b).json()["is_empty"]
a = [check("orders/preview")["confirmation_id"] for i in range(2)]
assert (
    c.post("orders", headers=h, json={"confirmation_id": a[0]}).json()["error"]["code"]
    == "HIGH_VALUE_NOT_ACKNOWLEDGED"
)
assert (
    c.post(
        "orders", headers=b, json={"confirmation_id": a[0], "high_value_ack": True}
    ).json()["error"]["code"]
    == "INVALID_CONFIRMATION"
)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    res = list(
        pool.map(
            lambda x: c.post(
                "orders", headers=h, json={"confirmation_id": x, "high_value_ack": True}
            ),
            a,
        )
    )
print([r.status_code for r in res])
assert sum(r.status_code == 201 for r in res) == 1
assert len(c.get("orders", headers=h).json()) == 1
assert not c.get("orders", headers=b).json()
print("All four diets, isolation, high value gate and concurrent checkout passed")
c.close()
