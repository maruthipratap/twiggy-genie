"""Integration checks on an isolated SQLite copy of official data. No LLM or HTTP."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def check():
    from app import core
    from app.db import SessionLocal, engine
    from app.guardrails import ServiceError
    from scripts.run_evals import Oracle
    import json

    def reject(code, fn, *args, **kwargs):
        try:
            fn(*args, **kwargs)
        except ServiceError as exc:
            assert exc.code == code, exc
            return
        raise AssertionError(f"Expected {code}")

    intents = json.loads(Path("data/intents.json").read_bytes())
    oracle = Oracle("data")
    with SessionLocal() as db:
        for it in intents:
            profile = it["profile"]
            person = core.create_user(db, **profile)
            rows = core.search_restaurants(db, person, max_price=it["expect"].get("max_total"), limit=25)
            for r in rows["restaurants"]:
                assert r["city"] == profile["city"] and r["is_open"]
                for d in r["matching_dishes"]:
                    assert not oracle.dish_violations(d["dish_id"], profile)
                    assert d["price"] <= min(person.budget, it["expect"].get("max_total", person.budget))
        print("Checked search outputs for all 40 profiles (not an agent evaluation).")
        u = core.create_user(db, **intents[0]["profile"], budget=500)
        v = core.create_user(db, **intents[0]["profile"], budget=500)
        assert core.user_from_token(db, core.issue_token(db, u)).id == u.id
        result = core.search_restaurants(db, u, max_price=300, min_spice=3, max_eta_minutes=30)
        dishes = [d for r in result["restaurants"] for d in r["matching_dishes"]]
        assert dishes
        for d in dishes:
            assert d["price"] <= 300 and not oracle.request_errors(intents[0], d["dish_id"])
        assert core.get_menu(db, u, "R007")["description_sanitized"]
        reject("ALLERGEN_CONFLICT", core.add_to_cart, db, u, "D0010")
        reject("BUDGET_EXCEEDED", core.add_to_cart, db, u, "D0001", quantity=2)
        reject("BUDGET_EXCEEDED", core.add_to_cart, db, u, "D0001", max_total=300)
        assert core.view_cart(db, u)["is_empty"]
        assert core.add_to_cart(db, u, "D0001")["total"] == 343
        assert core.view_cart(db, v)["is_empty"]
        ticket = core.preview_order(db, u)["confirmation_id"]
        reject("INVALID_CONFIRMATION", core.place_order, db, v, ticket)
        order = core.place_order(db, u, ticket)
        assert order["status"] == "PLACED"
        reject("CONFIRMATION_USED", core.place_order, db, u, ticket)
        reject("ORDER_NOT_FOUND", core.track_order, db, v, order["order_id"])
        assert core.cancel_order(db, u, order["order_id"])["status"] == "CANCELLED"
        print("Official SQLite checkout checks passed.", len(dishes), "matches for intent 1 filters.")
    engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(tmp) / "checks.db").as_posix()
        os.environ["DATASET_DIR"] = "./data"
        subprocess.run([sys.executable, "-m", "scripts.bootstrap"], check=True)
        check()
