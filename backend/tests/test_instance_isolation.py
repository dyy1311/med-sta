"""在同一进程中启动两个应用，均从自己的目录读写状态。"""
from fastapi.testclient import TestClient

from medsta.app import create_app
from medsta.session.service import SessionService
from tests.helpers import collect_until, upload_csv


def test_live_apps_keep_independent_sessions_and_templates(tmp_path):
    with TestClient(create_app(tmp_path / "one")) as first, TestClient(create_app(tmp_path / "two")) as second:
        a = first.post("/sessions").json()["session_id"]
        upload_csv(first, a, name="first.csv")
        assert second.get("/sessions").json()["sessions"] == []
        b = second.post("/sessions").json()["session_id"]
        upload_csv(second, b, name="second.csv")
        steps = [{"method": "describe", "target_columns": ["value"], "chart_type": "none"}]
        assert first.put("/templates/summary", json={"steps": steps}).is_success
        assert second.get("/templates").json()["templates"] == []
        for client, sid, label in [(first, a, "first.csv"), (second, b, "second.csv")]:
            assert [item["name"] for item in client.get("/sessions").json()["sessions"]] == [label]
            with client.websocket_connect(f"/ws/{sid}") as ws:
                ws.send_json({"type": "run_chain", "steps": steps})
                assert collect_until(ws, {"review_request"})[1]["type"] == "review_request"
                ws.send_json({"type": "review", "decision": "accept"})
                assert collect_until(ws, {"delivered"})[1]["type"] == "delivered"
            assert label in client.get(f"/report/{sid}?format=md").text
        assert first.delete(f"/sessions/{a}").is_success
        assert second.get(f"/export/{b}/0").is_success


def test_restore_without_resetting_another_live_app(tmp_path):
    with TestClient(create_app(tmp_path)) as original:
        sid = original.post("/sessions").json()["session_id"]
        upload_csv(original, sid)
        with TestClient(create_app(tmp_path)) as reopened:
            assert reopened.get(f"/sessions/{sid}/workspace").is_success
            assert original.app.state.service.manager.get(sid) is not reopened.app.state.service.manager.get(sid)


def test_direct_services_are_independent(tmp_path):
    first = SessionService(data_root=tmp_path / "a")
    second = SessionService(data_root=tmp_path / "b")
    sid = first.create_session()
    assert first.manager.get(sid) is not None
    assert second.manager.get(sid) is None
