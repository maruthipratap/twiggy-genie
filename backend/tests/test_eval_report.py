"""An interrupted evaluation must keep failed rows without scoring unrun tasks."""
import json
import sys

import pytest

from scripts import run_evals


def test_stop_on_error_keeps_failed_row(tmp_path, monkeypatch):
    intents = tmp_path / "intents.json"
    intents.write_text(json.dumps([{"id": 1}, {"id": 2}, {"id": 3}]))
    monkeypatch.setattr(run_evals, "Oracle", lambda _: None)
    seen = []

    def fake_run(client, base, oracle, it):
        seen.append(it["id"])
        failed = it["id"] == 2
        if failed:
            saved = json.loads((tmp_path / "results.json").read_text())
            assert saved["summary"]["intents_run"] == 1
        return dict(id=it["id"], planner="unknown" if failed else "model",
                    success=not failed, latency_s=1, tool_calls=2, text="request",
                    cart=[], checks={}, confirm_flow=None, violations=[], notes=[],
                    usage={"prompt_tokens": 10, "completion_tokens": 2},
                    error="Model rate limited" if failed else None)

    monkeypatch.setattr(run_evals, "run_intent", fake_run)
    monkeypatch.setattr(sys, "argv", ["run_evals", "--intents", str(intents),
                                     "--out", str(tmp_path), "--stop-on-error"])
    with pytest.raises(SystemExit, match="Stopped on runtime error"):
        run_evals.main()
    report = json.loads((tmp_path / "results.json").read_text())
    summary = report["summary"]
    assert seen == [1, 2]
    assert summary["intents_requested"] == 3 and summary["intents_run"] == 2
    assert summary["task_success"] == 1 and summary["errors"] == 1
    assert summary["prompt_tokens"] == 20
    assert "Model rate limited" in (tmp_path / "results.md").read_text()


def test_estimate_stops_before_next_intent(tmp_path, monkeypatch):
    intents = tmp_path / "cases.json"
    intents.write_text(json.dumps([{"id": 1}, {"id": 2}]))
    monkeypatch.setattr(run_evals, "Oracle", lambda _: None)
    monkeypatch.setattr(run_evals.config, "LLM_PRICE_IN", 1.0)

    def fake(client, base, oracle, it):
        assert it["id"] == 1
        return dict(id=1, text="test", success=True, planner="model", latency_s=1,
                    tool_calls=1, notes=[], cart=[], checks={}, confirm_flow=None, violations=[],
                    usage={"prompt_tokens": 1000, "completion_tokens": 0}, error=None)

    monkeypatch.setattr(run_evals, "run_intent", fake)
    monkeypatch.setattr(sys, "argv", ["run_evals", "--intents", str(intents),
                                      "--out", str(tmp_path), "--stop-at-usd", "0.001"])
    with pytest.raises(SystemExit, match="Estimated usage threshold"):
        run_evals.main()
    report = json.loads((tmp_path / "results.json").read_text())
    assert report["summary"]["intents_run"] == 1


def test_numbered_offer_audit_reproduces_snapshot():
    from pathlib import Path
    from scripts.audit_offers import audit

    base = Path(__file__).resolve().parents[1]
    folder = base.parent / "evals" / "dec23" / "model"
    records = json.loads((folder / "results.json").read_text())["results"]
    intents = {i["id"]: i for i in json.loads((base / "data/intents.json").read_text())}
    result = audit(records, intents, run_evals.Oracle(str(base / "data")))
    assert result["numbered_offers_checked"] == 24
    assert set(result["issues"]) == {10, 15, 17, 29}
    assert sum(map(len, result["issues"].values())) == 12
    assert json.loads(json.dumps(result)) == json.loads((folder / "offers.json").read_text())
