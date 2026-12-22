"""Start against the official snapshot. Never clear an existing catalogue."""
import json
from pathlib import Path
from subprocess import run
import sys

from app.db import Dish, Restaurant, SessionLocal, init_db
from app.config import DATASET_DIR


def verify():
    root = Path(DATASET_DIR)
    init_db()
    with SessionLocal() as db:
        empty = not db.query(Restaurant).first() and not db.query(Dish).first()
    if empty:
        run([sys.executable, "-m", "scripts.seed", "--dir", str(root)], check=True)
    with SessionLocal() as db:
        for model, stem, count in [(Restaurant, "restaurants", 120), (Dish, "dishes", 3000)]:
            rows = json.loads((root / (stem + ".json")).read_bytes())
            expected = {r["id"] for r in rows}
            actual = {row[0] for row in db.query(model.id)}
            if len(expected) != count or expected != actual:
                raise RuntimeError(f"{stem} differ from official IDs. Inspect the database before proceeding.")
            print("Verified", count, stem)


if __name__ == "__main__":
    verify()
