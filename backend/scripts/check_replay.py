# Run from backend after scripts.run_evals against a seeded local server.
import json
import sys
from pathlib import Path

from scripts.audit_offers import audit
from scripts.run_evals import Oracle


def verify(report, baseline, intents):
    rows = report["results"]
    current = {r["id"]: r for r in rows}
    if len(rows) != len(intents) or current.keys() != intents.keys():
        raise ValueError("Missing, duplicate or unexpected intent IDs")
    if report["summary"]["model"] != "local (no LLM)":
        raise ValueError("CI requires the local planner")
    for row in rows:
        if row["error"] or row["violations"] or row["confirm_flow"] is False:
            raise ValueError(("Execution, constraint or confirmation failure", row["id"]))
    for old in baseline["results"]:
        new = current[old["id"]]
        if old["success"] and not new["success"]:
            raise ValueError(("Previously passing task failed", old["id"]))
        if old["confirm_flow"] is True and new["confirm_flow"] is not True:
            raise ValueError(("Lost confirmation coverage", old["id"]))
    offers = audit(rows, intents, Oracle("data"))
    if offers["flagged_intents"]:
        raise ValueError(offers)
    print("Unsuccessful intents", [r["id"] for r in rows if not r["success"]])
    print("Numbered offers checked", offers["numbered_offers_checked"])


if __name__ == "__main__":
    verify(json.loads(Path(sys.argv[1]).read_text()),
           json.loads(Path("../evals/dec24/local/results.json").read_text()),
           {i["id"]: i for i in json.loads(Path("data/intents.json").read_text())})
