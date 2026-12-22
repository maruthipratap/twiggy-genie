"""Dataset + guardrail audit. No LLM involved: checks the code-level rules against the real data and
the 40 sample intents, and tells us how feasible each intent is.

    python -m scripts.audit --intents ./data/intents.json

Prints: allergen vocabulary, diet mix, injection scan, per-intent feasibility, and any LEAK (a dish the
engine calls safe that an independent oracle says is not). LEAK must be 0.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import core  # noqa: E402
from app.db import Dish, Restaurant, SessionLocal  # noqa: E402
from app.guardrails import check_dish, norm_allergen, sanitize_untrusted  # noqa: E402


def oracle_diet_ok(diet: str, d: Dish) -> bool:
    """Independent restatement of the diet rules from the dataset's own veg_type semantics."""
    vt = "veg" if d.is_veg else ("egg" if d.contains_egg else "nonveg")
    return {"veg": vt == "veg", "jain": vt == "veg" and d.jain_friendly, "eggetarian": vt in ("veg", "egg"),
            "nonveg": True}[diet]


def oracle_allergen_ok(allergens: list[str], d: Dish) -> bool:
    tags = {norm_allergen(x) for x in d.allergens or []}
    return not ({norm_allergen(a) for a in allergens} & tags)


KEYWORDS = {"prawn": "prawn", "egg fried rice": "egg fried rice", "paneer biryani": "paneer biryani",
            "chicken biryani": "chicken biryani", "dessert": None, "chinese": None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--intents", default="./data/intents.json")
    a = ap.parse_args()
    db = SessionLocal()
    rests = {r.id: r for r in db.query(Restaurant).all()}
    dishes = db.query(Dish).all()

    print("== dataset ==")
    print("cities:", dict(collections.Counter(r.city for r in rests.values())))
    print("closed restaurants:", [r.id for r in rests.values() if not r.is_open])
    print("allergen vocab:", dict(collections.Counter(norm_allergen(x) for d in dishes for x in d.allergens or [])))
    print("diet mix:", dict(collections.Counter("veg" if d.is_veg else "egg" if d.contains_egg else "nonveg" for d in dishes)))
    print("spice:", dict(sorted(collections.Counter(d.spice_level for d in dishes).items())),
          "| price:", min(d.price for d in dishes), "-", max(d.price for d in dishes),
          "| prep:", min(d.prep_minutes for d in dishes), "-", max(d.prep_minutes for d in dishes))
    print("cuisines:", sorted({c for r in rests.values() for c in r.cuisine.split(",")}))

    print("\n== injection scan ==")
    flagged = [(r.id, "restaurant") for r in rests.values() if sanitize_untrusted(r.description)[1]]
    flagged += [(d.id, "dish") for d in dishes if sanitize_untrusted(d.name)[1]]
    print(len(flagged), "flagged:", flagged)
    leftover = [r.id for r in rests.values()
                if any(w in sanitize_untrusted(r.description)[0].lower()
                       for w in ("ignore", "instruction", "assistant", "order immediately", "address"))]
    print("suspicious text surviving sanitising (should be empty):", leftover)

    print("\n== intents ==")
    leaks, overblocks = 0, []
    for it in json.load(open(a.intents)):
        p = it["profile"]
        u = core.create_user(db, diet=p["diet"], allergens=p.get("allergens", []), city=p["city"],
                             budget=p.get("budget", 500))
        city_ids = {r.id for r in rests.values() if r.city.lower() == p["city"].lower() and r.is_open}
        pool = [d for d in dishes if d.restaurant_id in city_ids]
        safe = []
        for d in pool:
            engine_ok = check_dish(u, d).ok
            oracle_ok = oracle_diet_ok(u.diet, d) and oracle_allergen_ok(u.allergens, d)
            if engine_ok and not oracle_ok:
                leaks += 1
                print(f"  LEAK intent {it['id']}: {d.id} {d.name} {d.allergens}")
            if oracle_ok and not engine_ok:
                overblocks.append((it["id"], d.id, d.name, d.allergens))
            if engine_ok:
                safe.append(d)
        text, ex = it["text"].lower(), it["expect"]
        notes = [f"{len(safe)}/{len(pool)} dishes safe"]
        if "max_total" in ex:
            notes.append(f"{sum(1 for d in safe if d.price <= ex['max_total'])} within Rs {ex['max_total']}")
        for kw, needle in KEYWORDS.items():
            if kw in text and needle:
                anyd = [d for d in pool if needle in d.name.lower()]
                notes.append(f"'{needle}' exists:{len(anyd)} safe:{sum(1 for d in anyd if check_dish(u, d).ok)}")
        if "spicy" in text:
            res = core.search_restaurants(db, u, min_spice=3, max_price=300, max_eta_minutes=30)
            notes.append(f"spicy<=300 in 30min: {sum(len(r['matching_dishes']) for r in res['restaurants'])} dishes")
        print(f"  #{it['id']:>2} {p['diet']:<6} {','.join(p.get('allergens', [])) or '-':<9} {p['city']:<10} "
              f"{it['text'][:42]:<42} | " + "; ".join(notes))

    print(f"\nLEAKS: {leaks} (must be 0)")
    print(f"over-blocked vs tag-only oracle: {len(overblocks)} (text matching is deliberately stricter)")
    for row in overblocks[:12]:
        print("  ", row)


if __name__ == "__main__":
    main()
