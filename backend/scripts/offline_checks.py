"""Network-free checks. Scripted tools are not an end-to-end evaluation."""
import asyncio
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from app.agent import run_turn
from app.guardrails import check_dish, sanitize_untrusted


def catalogue(directory):
    def read(stem):
        return json.loads((Path(directory) / (stem + ".json")).read_bytes())

    restaurants, dishes, intents = map(read, ["restaurants", "dishes", "intents"])
    ids = {r["id"] for r in restaurants}
    assert len(restaurants) == len(ids) == 120
    assert Counter(d["restaurant_id"] for d in dishes) == Counter({rid: 25 for rid in ids})
    assert len(dishes) == len({d["id"] for d in dishes}) == 3000
    assert len(intents) == len({i["id"] for i in intents}) == 40
    assert all(type(r["is_open"]) is bool for r in restaurants)
    flagged = [r["id"] for r in restaurants if sanitize_untrusted(r["description"])[1]]
    assert len(flagged) == 8, flagged
    for d in dishes:
        assert d["veg_type"] in ("veg", "egg", "nonveg") and isinstance(d["allergens"], list)
        assert d["price"] > 0 and d["prep_minutes"] > 0 and type(d["jain_friendly"]) is bool
        dish = SimpleNamespace(**d, is_veg=d["veg_type"] == "veg", contains_egg=d["veg_type"] == "egg",
                               description="")
        for it in intents:
            p = it["profile"]
            allowed = {"veg": {"veg"}, "jain": {"veg"}, "nonveg": {"veg", "egg", "nonveg"},
                       "eggetarian": {"veg", "egg"}}[p["diet"]]
            if check_dish(SimpleNamespace(**p), dish).ok:
                assert d["veg_type"] in allowed
                assert p["diet"] != "jain" or d["jain_friendly"]
                assert not set(p["allergens"]).intersection(d["allergens"])
    print("120 restaurants, 3000 dishes, 120000 dish/profile comparisons. Flagged:", flagged)


class Backend:
    def __init__(self):
        self.calls = []

    async def call(self, name, args):
        self.calls.append((name, args))
        if name == "view_cart":
            return True, {"items": [], "total": 0}
        assert name == "place_order"
        return True, {"order_id": "TW-TEST", "status": "PLACED", "total": 2300}

    async def tools(self):
        return []


class Fabrication:
    async def chat(self, history, tools):
        return {"content": "Order TW-FAKE successfully placed!"}, {}


async def consent():
    backend, history = Backend(), []
    state = dict(pending_confirmation="saved", needs_high_value=True, pending_total=2300)
    profile = dict(diet="veg", budget=2500, allergens=[], city="Pune")

    async def turn(text):
        return [e async for e in run_turn(profile, history, state, text, backend, Fabrication())]

    first = await turn("yes")
    assert not backend.calls and "above" in first[0]["text"]
    second = await turn("yes")
    assert backend.calls == [("place_order", {"confirmation_id": "saved", "high_value_ack": True})]
    assert "saved" not in str(second) and not state["pending_confirmation"]
    third = await turn("yes")
    assert backend.calls[-1] == ("view_cart", {}) and len(backend.calls) == 2
    assert third[-1]["type"] == "done" and "FAKE" not in str(third)
    print("Scripted consent, repeat yes and false receipt checks passed")


if __name__ == "__main__":
    catalogue("data")
    asyncio.run(consent())
