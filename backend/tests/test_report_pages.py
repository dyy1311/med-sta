"""按表读取摘要，打开结果时才读取对应文件。"""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from medsta.agents.discussion import AnalysisPlan, PlanStep
from medsta.app import create_app
from tests.helpers import upload_csv


def add_report(client, sid, dataset_id, rid):
    plan = AnalysisPlan(message="test", steps=[PlanStep(title=rid, method="describe", chart_type="none")])
    report = {
        "report_id": rid, "dataset_id": dataset_id,
        "steps": [{"title": rid, "method": "describe", "result": {"mean": 5},
                   "table": {"columns": ["x"], "rows": [{"x": 5}]}}],
    }
    client.app.state.service._save_report(sid, report, plan)


@pytest.fixture
def populated(client, session_id):
    sid = session_id
    upload_csv(client, sid)
    upload_csv(client, sid, name="second.csv")
    a, b = client.app.state.service.manager.get(sid).datasets
    for i in range(13):
        add_report(client, sid, a, f"r{i}")
    add_report(client, sid, b, "other")
    add_report(client, sid, a, "latest")
    return sid, a, b


def test_compact_restore_and_cursor(client, populated, data_root, monkeypatch):
    sid, a, b = populated
    reads = []
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path.parent.name == "reports":
            reads.append(path.stem)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    root = f"/sessions/{sid}"
    with TestClient(create_app(data_root)) as reopened:
        state = reopened.get(f"{root}/workspace?history=compact").json()
        assert reads == []
        assert state["previous_reports"] == [] and state["report_id"] == "latest"
        page = state["report_pages"][a]
        assert page["total"] == 13 and page["next_before"] == "r3"
        assert [r["report_id"] for r in page["items"]] == [f"r{i}" for i in range(3, 13)]
        assert "steps" not in page["items"][0]
        assert state["report_pages"][b]["items"][0]["title"] == "other"
        add_report(reopened, sid, a, "new")
        url = f"{root}/reports?dataset_id={a}"
        older = reopened.get(f"{url}&before=r3&limit=3").json()
        assert [r["report_id"] for r in older["items"]] == ["r0", "r1", "r2"]
        assert older["next_before"] is None
        assert reopened.get(f"{url}&before=other").status_code == 404
        for n in (0, 51):
            assert reopened.get(f"{url}&limit={n}").status_code == 422
        assert reads == []
        assert reopened.get(f"{root}/reports/r1").json()["steps"][0]["table"]["rows"] == [{"x": 5}]
        assert reads == ["r1"]
        assert len(reopened.get(f"{root}/workspace").json()["previous_reports"]) == 15
        assert reopened.delete(f"{root}/workspace/outputs").is_success
        assert reopened.get(f"{root}/reports/r1").status_code == 404
        assert reopened.get(url).json()["items"] == []


def test_missing_archive_and_legacy_index(populated, data_root):
    import json

    sid, a, _ = populated
    folder = data_root / sid
    root = f"/sessions/{sid}"
    path = folder / "snapshot.json"
    snapshot = json.loads(path.read_text())
    snapshot.pop("report_summaries", None)
    path.write_text(json.dumps(snapshot))
    with TestClient(create_app(data_root)) as reopened:
        assert reopened.get(f"{root}/reports?dataset_id={a}").json()["total"] == 13
        (folder / "reports" / "r2.json").unlink()
        assert reopened.get(f"{root}/reports/r2").status_code == 404
        assert reopened.get(f"{root}/reports/r1").is_success
        assert reopened.get(f"{root}/reports/latest").is_success


def test_replay_omits_old_table_payloads(client, populated):
    sid, _, _ = populated
    log = client.app.state.service.event_log
    notes = {
        "multiplicity_warning": "Use adjusted_p",
        "method_note": "Method reference",
        "strategy": {"steps": ["Compare groups"], "final_method": "Dunn"},
        "chart_error": "No chart",
    }
    step = {
        "method": "describe", "title": "first",
        "result": {**notes, "mean": 5, "pairwise": {"rows": [5]}}, "table": {"rows": [5]},
    }
    log.commit(sid, {"type": "step_result", "step": step})
    for rid in ("r1", "latest"):
        log.commit(sid, {"type": "review_request", "report": {"report_id": rid, "steps": [step]}})
    with client.websocket_connect(f"/ws/{sid}") as ws:
        ws.send_json({"type": "resume", "last_seq": 0, "history": "compact"})
        step_event, old, latest = [ws.receive_json() for _ in range(3)]
        assert "table" not in step_event["step"]
        assert "table" not in old["report"]["steps"][0] and old["summary_only"]
        assert old["report"]["steps"][0]["result"] == notes
        assert latest["report"]["steps"] == [step]
    assert log.read_after(sid, 0)[0]["step"] == step
