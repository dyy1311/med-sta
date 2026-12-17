"""跨工作表、同名文件和重启后的导出必须指向原分析。"""
import hashlib
import io
import json
import threading
import zipfile

from fastapi.testclient import TestClient

from medsta.app import create_app
from tests.helpers import collect_until, upload_csv


def _run(ws, column="value", *, clean=False):
    steps = [{"method": "describe", "target_columns": [column], "chart_type": "histogram"}]
    if clean:
        steps.insert(0, {"method": "dedupe", "target_columns": [], "chart_type": "none"})
    ws.send_json({"type": "run_chain", "steps": steps})
    _, review = collect_until(ws, {"review_request"})
    assert review["type"] == "review_request", review
    assert all(step["status"] == "success" for step in review["report"]["steps"])
    ws.send_json({"type": "review", "decision": "accept"})
    _, delivery = collect_until(ws, {"delivered"})
    assert delivery["type"] == "delivered"
    return review["report"]


def _image(client, url):
    response = client.get(url)
    assert response.status_code == 200
    assert response.content.startswith(b"\x89PNG")
    return hashlib.sha256(response.content).hexdigest()


def test_export_origin_survives_switch_and_restart(client, session_id, data_root):
    sid = session_id
    a = upload_csv(client, sid, name="first.csv")["dataset_id"]
    b = upload_csv(client, sid, b"value,age\n1,30\n2,30\n3,31\n10,90\n", "second.csv")["dataset_id"]
    workspace = f"/sessions/{sid}/workspace"
    with client.websocket_connect(f"/ws/{sid}") as ws:
        assert client.post(f"{workspace}/{a}/activate").is_success
        first = _run(ws)
        rid = first["report_id"]
        image = f"/export/{sid}/0?format=png&report_id={rid}"
        original = _image(client, image)
        assert client.post(f"{workspace}/{b}/activate").is_success
        second = _run(ws, "age")
        latest = _image(client, f"/export/{sid}/0?format=png")
        assert original != latest
        assert _image(client, image) == original
        doc = client.get(f"/report/{sid}?format=md&report_id={rid}")
        assert "first.csv" in doc.text and "second.csv" not in doc.text
        assert first["dataset_id"] == a and second["dataset_id"] == b
        assert client.post(f"{workspace}/{a}/activate").is_success

    with TestClient(create_app(data_root=data_root)) as reopened:
        assert "second.csv" in reopened.get(f"/report/{sid}?format=md").text
        assert _image(reopened, f"/export/{sid}/0?format=png") == latest
        assert _image(reopened, image) == original
        assert "first.csv" in reopened.get(f"/report/{sid}?format=md&report_id={rid}").text
        assert "value" in reopened.get(f"/export/{sid}/0?report_id={rid}").text
        state = reopened.get(workspace).json()
        assert state["previous_reports"] == [first]
        assert state["report_id"] == second["report_id"]


def test_same_dataset_retains_original_docx_chart(client, session_id):
    sid = session_id
    upload_csv(client, sid)
    with client.websocket_connect(f"/ws/{sid}") as ws:
        first = _run(ws)
        original = _image(client, f"/export/{sid}/0?format=png")
        _run(ws, "age")
    doc = client.get(f"/report/{sid}?report_id={first['report_id']}")
    with zipfile.ZipFile(io.BytesIO(doc.content)) as archive:
        assert hashlib.sha256(archive.read("word/media/image1.png")).hexdigest() == original


def test_chart_export_uses_cleaned_input_without_workspace_writes(client, session_id):
    sid = session_id
    upload_csv(client, sid, b"value\n1\n1\n1\n2\n4\n8\n")
    with client.websocket_connect(f"/ws/{sid}") as ws:
        report = _run(ws, clean=True)
    directory = client.app.state.service.manager.get(sid).data.artifact_dir
    original = hashlib.sha256((directory / report["steps"][1]["artifact"]).read_bytes()).hexdigest()
    before = {p: p.stat().st_mtime_ns for p in directory.iterdir()}
    assert _image(client, f"/export/{sid}/1?format=png") == original
    assert client.get(f"/export/{sid}/1?format=jpg").is_success
    assert {p: p.stat().st_mtime_ns for p in directory.iterdir()} == before


def test_legacy_snapshot_with_ambiguous_origin_preserves_table_only(client, session_id, data_root):
    sid = session_id
    upload_csv(client, sid)
    upload_csv(client, sid, name="other.csv")
    with client.websocket_connect(f"/ws/{sid}") as ws:
        _run(ws)
    path = data_root / sid / "snapshot.json"
    snapshot = json.loads(path.read_text())
    snapshot.pop("report_plan")
    snapshot["report"].pop("dataset_id")
    path.write_text(json.dumps(snapshot))

    with TestClient(create_app(data_root=data_root)) as reopened:
        assert reopened.get(f"/export/{sid}/0?format=csv").is_success
        for url in (f"/report/{sid}", f"/export/{sid}/0?format=png"):
            response = reopened.get(url)
            assert response.status_code == 404
            assert "来源" in response.json()["detail"]


def test_old_single_table_snapshot_does_not_render_with_unexecuted_draft(client, session_id, data_root):
    sid = session_id
    upload_csv(client, sid)
    with client.websocket_connect(f"/ws/{sid}") as ws:
        _run(ws)
    path = data_root / sid / "snapshot.json"
    snapshot = json.loads(path.read_text())
    snapshot.pop("report_plan")
    snapshot["report"].pop("dataset_id")
    snapshot["plan"]["steps"][0]["target_columns"] = ["age"]
    path.write_text(json.dumps(snapshot))

    with TestClient(create_app(data_root=data_root)) as reopened:
        assert "value" in reopened.get(f"/export/{sid}/0?format=csv").text
        assert "cohort.csv" in reopened.get(f"/report/{sid}?format=md").text
        assert reopened.get(f"/export/{sid}/0?format=jpg").status_code == 404


def test_derived_report_preserves_first_cleaning_after_restart(client, session_id, data_root):
    sid = session_id
    upload_csv(client, sid, b"key,value\nA,1\nA,11\nB,2\nB,50\nC,5\nC,95\n")
    with client.websocket_connect(f"/ws/{sid}") as ws:
        for keep in ("first", "last"):
            ws.send_json({"type": "run_chain", "steps": [{
                "method": "dedupe", "target_columns": [], "chart_type": "none",
                "params": {"columns": ["key"], "keep": keep},
            }]})
            _, review = collect_until(ws, {"review_request"})
            assert review["type"] == "review_request", review
            assert review["report"]["steps"][0]["result"]["cleaned_dataset"]
            _, added = collect_until(ws, {"dataset_added"})
            if keep == "first":
                first_id = added["dataset_id"]
            ws.send_json({"type": "review", "decision": "accept"})
            assert collect_until(ws, {"delivered"})[1]["type"] == "delivered"
        assert client.post(f"/sessions/{sid}/workspace/{first_id}/activate").is_success
        _run(ws)
        original = _image(client, f"/export/{sid}/0?format=png")

    with TestClient(create_app(data_root=data_root)) as reopened:
        assert reopened.app.state.service.manager.get(sid).data.df["value"].tolist() == [1, 2, 5]
        assert _image(reopened, f"/export/{sid}/0?format=png") == original


def test_plot_blocks_output_clear_while_rendering(client, session_id, monkeypatch):
    from medsta.stats import plotting

    sid = session_id
    upload_csv(client, sid)
    started, resume = threading.Event(), threading.Event()
    render = plotting.render_chart

    def paused(*args, **kwargs):
        started.set()
        assert resume.wait(8)
        return render(*args, **kwargs)

    with client.websocket_connect(f"/ws/{sid}") as ws:
        _run(ws)
        monkeypatch.setattr(plotting, "render_chart", paused)
        ws.send_json({"type": "plot_later", "step_index": 0, "chart_type": "histogram"})
        try:
            assert started.wait(5)
            response = client.delete(f"/sessions/{sid}/workspace/outputs")
        finally:
            resume.set()
        assert collect_until(ws, {"review_request"})[1]["type"] == "review_request"
        assert response.status_code == 409


def test_cannot_edit_previous_report_while_next_run_starts(client, session_id, monkeypatch):
    import asyncio

    from medsta.pipeline.workflow import AnalysisWorkflow

    sid = session_id
    upload_csv(client, sid)
    start = AnalysisWorkflow.start
    resume = threading.Event()

    async def paused(self, execution):
        assert await asyncio.to_thread(resume.wait, 8)
        return await start(self, execution)

    with client.websocket_connect(f"/ws/{sid}") as ws:
        _run(ws)
        monkeypatch.setattr(AnalysisWorkflow, "start", paused)
        ws.send_json({"type": "run_chain", "steps": [
            {"method": "describe", "target_columns": ["age"], "chart_type": "histogram"},
        ]})
        try:
            for action in ("plot_later", "retry_step", "amend_step"):
                ws.send_json({"type": action, "step_index": 0, "index": 0, "chart_type": "histogram"})
                _, reply = collect_until(ws, {"error", "review_request"})
                assert reply.get("code") == "SESSION_BUSY"
        finally:
            resume.set()
        _, review = collect_until(ws, {"review_request"})
        assert review["report"]["steps"][0]["table"]["rows"][0]["column"] == "age"


def test_history_survives_log_rotation_and_one_damaged_archive(client, session_id, data_root):
    sid = session_id
    upload_csv(client, sid)
    with client.websocket_connect(f"/ws/{sid}") as ws:
        first, middle, last = [_run(ws, col) for col in ("age", "value", "age")]
    folder = data_root / sid
    snapshot = json.loads((folder / "snapshot.json").read_text())
    ids = [first["report_id"], middle["report_id"]]
    assert snapshot["archived_report_ids"] == ids
    assert snapshot["report"] == last and "previous_reports" not in snapshot
    (folder / "events.jsonl").write_text("")
    (folder / "reports" / f"{ids[0]}.json").write_text("{invalid")
    workspace = f"/sessions/{sid}/workspace"
    with TestClient(create_app(data_root)) as reopened:
        state = reopened.get(workspace).json()
        assert state["previous_reports"] == [middle]
        assert state["report"] == last
        assert reopened.get(f"/export/{sid}/0?report_id={ids[0]}").status_code == 404
        assert reopened.get(f"/export/{sid}/0?report_id={ids[1]}").is_success
        assert reopened.delete(f"{workspace}/outputs").is_success
        assert not list((folder / "reports").glob("*.json"))
    with TestClient(create_app(data_root)) as cleared:
        state = cleared.get(workspace).json()
        assert state["previous_reports"] == [] and state["report"] is None
        assert len(state["datasets"]) == 1
        for rid in (*ids, last["report_id"]):
            assert cleared.get(f"/report/{sid}?report_id={rid}").status_code == 404


def test_updated_report_is_archived_once_with_final_chart(client, session_id, data_root):
    sid = session_id
    upload_csv(client, sid)
    with client.websocket_connect(f"/ws/{sid}") as ws:
        first = _run(ws)
        ws.send_json({"type": "plot_later", "step_index": 0, "chart_type": "boxplot"})
        _, update = collect_until(ws, {"review_request"})
        assert update["report"]["report_id"] == first["report_id"]
        expected = _image(client, f"/export/{sid}/0?format=png")
        _run(ws, "age")
    with TestClient(create_app(data_root)) as reopened:
        state = reopened.get(f"/sessions/{sid}/workspace").json()
        assert state["previous_reports"] == [update["report"]]
        assert _image(reopened, f"/export/{sid}/0?format=png&report_id={first['report_id']}") == expected


def test_report_after_clear_survives_missing_event_log(client, session_id, data_root):
    sid = session_id
    upload_csv(client, sid)
    workspace = f"/sessions/{sid}/workspace"
    cleared = client.delete(f"{workspace}/outputs").json()["outputs_cleared_seq"]
    with client.websocket_connect(f"/ws/{sid}") as ws:
        previous, latest = _run(ws), _run(ws, "age")
    (data_root / sid / "events.jsonl").write_text("")
    with TestClient(create_app(data_root)) as reopened:
        state = reopened.get(workspace).json()
        assert state["previous_reports"] == [previous] and state["report"] == latest
        assert state["profile_seq"] >= cleared
        next_clear = reopened.delete(f"{workspace}/outputs").json()
        assert next_clear["outputs_cleared_seq"] > cleared


def test_clear_rejects_snapshot_failure_before_removing_outputs(client, session_id, monkeypatch):
    sid = session_id
    upload_csv(client, sid)
    with client.websocket_connect(f"/ws/{sid}") as ws:
        previous, latest = _run(ws), _run(ws, "age")
    service = client.app.state.service
    before = service.event_log.latest_seq(sid)
    workspace = f"/sessions/{sid}/workspace"
    with monkeypatch.context() as patch:
        patch.setattr(service._store, "save", lambda *_: False)
        assert client.delete(f"{workspace}/outputs").status_code == 500
    assert service.event_log.latest_seq(sid) == before
    state = client.get(workspace).json()
    assert state["previous_reports"] == [previous] and state["report"] == latest
    for report in [previous, latest]:
        rid = report["report_id"]
        assert client.get(f"/report/{sid}?report_id={rid}").is_success
        assert (service._store.path_for(sid).parent / report["dataset_id"] / "artifacts"
                / report["steps"][0]["artifact"]).is_file()
    assert client.delete(f"{workspace}/outputs").is_success
    assert client.get(workspace).json()["report"] is None
