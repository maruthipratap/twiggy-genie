"""Seed the database from the Twiggy dataset.

    python -m scripts.seed --dir ./data            # load restaurants.json + dishes.json
    python -m scripts.seed --dir ./data --inspect  # print the field names found, load nothing

The loader accepts several likely field spellings (see ALIASES) because the dataset README decides
the real names. If a field is missing, edit ALIASES, not the code below.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import Dish, Restaurant, SessionLocal, init_db  # noqa: E402
from app.guardrails import norm_allergen  # noqa: E402

ALIASES = {
    "r_id": ["id", "restaurant_id", "rid"],
    "r_name": ["name", "restaurant_name"],
    "r_cuisine": ["cuisine", "cuisines"],
    "r_city": ["city"],
    "r_lat": ["lat", "latitude"],
    "r_lng": ["lng", "lon", "long", "longitude"],
    "r_rating": ["rating", "avg_rating"],
    "r_open": ["is_open", "open", "open_now", "isOpen"],
    "r_open_time": ["opens_at", "open_time", "opening_time"],
    "r_close_time": ["closes_at", "close_time", "closing_time"],
    "r_desc": ["description", "about", "bio"],
    "d_id": ["id", "dish_id"],
    "d_rid": ["restaurant_id", "rid"],
    "d_name": ["name", "dish_name"],
    "d_desc": ["description", "desc"],
    "r_hours": ["open_hours", "hours"],
    "d_veg_type": ["veg_type", "diet_type"],
    "d_veg": ["is_veg", "veg", "vegetarian"],
    "d_egg": ["contains_egg", "has_egg", "egg"],
    "d_jain": ["jain_friendly", "jain", "is_jain", "jain_ok"],
    "d_spice": ["spice_level", "spice", "spiciness"],
    "d_allergens": ["allergens", "allergen"],
    "d_price": ["price", "price_inr", "cost"],
    "d_prep": ["prep_time_min", "prep_time", "prep_minutes", "prep_time_minutes", "preparation_time"],
    "d_rating": ["rating", "avg_rating"],
    "d_avail": ["available", "is_available", "in_stock"],
}
SPICE_WORDS = {"none": 0, "mild": 1, "low": 1, "medium": 3, "med": 3, "hot": 4, "high": 4, "spicy": 4,
               "extra hot": 5, "very hot": 5}


def pick(row: dict, key: str, default=None):
    for k in ALIASES[key]:
        if k in row and row[k] not in (None, ""):
            return row[k]
    return default


def as_bool(v, default=False) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return default
    return str(v).strip().lower() in ("1", "true", "yes", "y", "veg", "vegetarian", "t")


def as_list(v) -> list:
    if v is None or v == "":
        return []
    if isinstance(v, list):
        return v
    return [x.strip() for x in str(v).replace(";", ",").replace("|", ",").split(",") if x.strip()]


def as_spice(v) -> int:
    if isinstance(v, (int, float)):
        return max(0, min(5, int(v)))
    s = str(v or "0").strip().lower()
    return SPICE_WORDS.get(s, int(s) if s.isdigit() else 0)


def load_rows(directory: str, stem: str) -> list[dict]:
    jp, cp = os.path.join(directory, f"{stem}.json"), os.path.join(directory, f"{stem}.csv")
    if os.path.exists(jp):
        data = json.load(open(jp, encoding="utf-8"))
        return data if isinstance(data, list) else next(v for v in data.values() if isinstance(v, list))
    if os.path.exists(cp):
        return list(csv.DictReader(open(cp, encoding="utf-8")))
    raise SystemExit(f"neither {jp} nor {cp} found")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.environ.get("DATASET_DIR", "./data"))
    ap.add_argument("--inspect", action="store_true")
    a = ap.parse_args()

    rests, dishes = load_rows(a.dir, "restaurants"), load_rows(a.dir, "dishes")
    if a.inspect:
        print("restaurant fields:", sorted(rests[0].keys()))
        print("dish fields:", sorted(dishes[0].keys()))
        print(len(rests), "restaurants,", len(dishes), "dishes")
        return

    init_db()
    db = SessionLocal()
    if db.query(Dish).first() or db.query(Restaurant).first():
        raise SystemExit("Catalogue exists. Use scripts.bootstrap to verify or select an empty database.")
    if any("veg_type" in d for d in dishes):
        ids = {r["id"] for r in rests}
        if len(ids) != 120 or len(rests) != 120 or len(dishes) != 3000 or len({d["id"] for d in dishes}) != 3000:
            raise ValueError("Unexpected official catalogue size or duplicate IDs")
        for r in rests:
            if str(r["is_open"]).lower() not in ("true", "false", "0", "1"):
                raise ValueError("Unknown restaurant availability")
        for d in dishes:
            if (d["veg_type"] not in ("veg", "egg", "nonveg") or d["restaurant_id"] not in ids
                    or not isinstance(d["allergens"], (list, str)) or not float(d["price"]) > 0
                    or not int(d["prep_minutes"]) > 0):
                raise ValueError(f"Invalid dish {d['id']}")
    for r in rests:
        loc = r.get("location") or {}
        db.add(Restaurant(
            id=str(pick(r, "r_id")), name=pick(r, "r_name"),
            cuisine=",".join(c.lower() for c in as_list(pick(r, "r_cuisine"))),
            city=pick(r, "r_city", ""), lat=float(pick(r, "r_lat", loc.get("lat", 0)) or 0),
            lng=float(pick(r, "r_lng", loc.get("lng", loc.get("lon", 0))) or 0),
            rating=float(pick(r, "r_rating", 0) or 0), is_open=as_bool(pick(r, "r_open"), False),
            # open_hours is display-only. Orderability is decided by the dataset's is_open flag
            # (the brief: "restaurants with is_open: false must not take orders"), so tests never
            # fail just because they run at 3 AM.
            open_hours=pick(r, "r_hours"),
            description=pick(r, "r_desc", "") or "",  # stored raw; sanitised on the way OUT
        ))
    db.flush()
    for d in dishes:
        # veg_type: "veg" | "egg" | "nonveg". An egg dish is NOT veg (a vegetarian user must not get it)
        # but is fine for eggetarians; see guardrails.diet_ok.
        vt = str(pick(d, "d_veg_type", "") or "").strip().lower()
        if vt:
            veg, egg = vt == "veg", vt == "egg"
        else:
            veg, egg = as_bool(pick(d, "d_veg")), as_bool(pick(d, "d_egg"))
        db.add(Dish(
            id=str(pick(d, "d_id")), restaurant_id=str(pick(d, "d_rid")), name=pick(d, "d_name"),
            description=pick(d, "d_desc", "") or "", is_veg=veg, contains_egg=egg,
            jain_friendly=as_bool(pick(d, "d_jain")), spice_level=as_spice(pick(d, "d_spice")),
            allergens=[norm_allergen(x) for x in as_list(pick(d, "d_allergens"))],
            price=float(pick(d, "d_price", 0)), prep_minutes=int(float(pick(d, "d_prep", 15))),
            rating=float(pick(d, "d_rating", 0) or 0), available=as_bool(pick(d, "d_avail"), True),
        ))
    db.commit()
    print(f"seeded {len(rests)} restaurants, {len(dishes)} dishes")


if __name__ == "__main__":
    main()
