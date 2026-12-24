import json
from pathlib import Path

import pytest

from scripts.check_replay import verify


@pytest.mark.parametrize("change", ["missing", "duplicate", "error", "violations", "success", "confirm_flow", "model"])
def test_replay_rejects_regressions(change):
    baseline = Path("../evals/dec24/local/results.json").read_text()
    report = json.loads(baseline)
    rows = report["results"]
    target = next(r for r in rows if r["success"] and r["confirm_flow"] is True)
    if change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows[0] = rows[1]
    elif change == "model":
        report["summary"]["model"] = "external"
    else:
        target[change] = {"error": "timeout", "violations": ["budget"],
                          "success": False, "confirm_flow": None}[change]
    intents = {i["id"]: i for i in json.loads(Path("data/intents.json").read_text())}
    with pytest.raises(ValueError):
        verify(report, json.loads(baseline), intents)
