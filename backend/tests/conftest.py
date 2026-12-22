"""One database for the whole test session (the app builds its engine once per process)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "test_session.db")
os.environ["DATABASE_URL"] = f"sqlite:///{DB}"
sys.path.insert(0, ROOT)

import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def seeded_db():
    if os.path.exists(DB):
        os.remove(DB)
    subprocess.run([sys.executable, "scripts/make_sample_data.py", "./data_sample"], cwd=ROOT, check=True,
                   capture_output=True)
    subprocess.run([sys.executable, "-m", "scripts.seed", "--dir", "./data_sample"], cwd=ROOT, check=True,
                   capture_output=True)
    yield
    from app.db import engine
    engine.dispose()
    if os.path.exists(DB):
        os.remove(DB)
