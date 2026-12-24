# Supplemental browse-to-cart checks against the local planner.
import sys

import httpx

from scripts.audit_offers import audit
from scripts.run_evals import Oracle, stream_chat


CASES = [
    ("veg", "peanut", 300, "show spicy options under 300"),
    ("jain", "peanut", 500, "suggest a light lunch"),
    ("eggetarian", "soy", 400, "show spicy options under 400"),
    ("nonveg", "peanut", 500, "show chicken biryani", "Hyderabad"),
    ("nonveg", "peanut", 500, "show chicken biryani", "Bengaluru", "No matching dishes"),
    ("eggetarian", "soy", 400, "show options under 400", "Bengaluru", "What dish or cuisine"),
]


def check(client, oracle, diet, allergy, budget, text, city=None, expected=None):
    profile = dict(diet=diet, city=city or "Bengaluru", allergens=[allergy], budget=budget)
    token = client.post("/api/eval/token", json=profile).raise_for_status().json()["token"]
    headers = {"Authorization": "Bearer " + token}

    def get(path):
        return client.get("/api/" + path, headers=headers).raise_for_status().json()

    events, _ = stream_chat(client, str(client.base_url).rstrip("/"), token, text)
    assert not any(e["type"] == "error" for e in events)
    conv = next(e["id"] for e in events if e["type"] == "conversation")
    reply = "".join(e["text"] for e in events if e["type"] == "text")
    assert not get("cart")["items"] and not get("orders")
    if expected:
        assert reply.startswith(expected) and reply.count("?") == 1 and len(reply.splitlines()) == 1, reply
        print(diet, city, reply)
        return 0
    intent = dict(profile=profile, text=text, expect={})
    report = audit([dict(id=1, text=text, reply=reply)], {1: intent}, oracle)
    count = report["numbered_offers_checked"]
    lines = reply.splitlines()
    assert count and count == len(lines) - 1, reply
    assert not report["issues"], report
    for n, line in enumerate(lines[:-1], 1):
        assert line.startswith(f"{n}. "), line

    picked, _ = stream_chat(client, str(client.base_url).rstrip("/"), token, "first", conv)
    assert not any(e["type"] == "error" for e in picked)
    assert not get("orders")
    cart = get("cart")
    item, = cart["items"]
    dish = oracle.dishes[item["dish_id"]]
    venue = oracle.rests[dish["restaurant_id"]]
    label = "1. {} at {} · Rs {} · ".format(dish["name"], venue["name"], dish["price"])
    assert lines[0].startswith(label), (label, lines[0])
    assert cart["total"] == dish["price"] <= budget
    print(diet, count, "offers verified, first selection matched")
    return count


if __name__ == "__main__":
    catalogue = Oracle("data")
    with httpx.Client(base_url=sys.argv[1], timeout=30) as session:
        print("Verified offers", sum(check(session, catalogue, *case) for case in CASES))
