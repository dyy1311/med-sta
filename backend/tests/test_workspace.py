"""012 多工作区：多数据集上传/激活/按激活工作区执行。"""
from pathlib import Path

import pandas as pd
import pytest
from agently.core.storage import LocalRecordStore
from fastapi.testclient import TestClient

from medsta.agents.discussion import AnalysisPlan, DiscussionAgent, PlanOption, PlanStep
from medsta.app import create_app
from medsta.session.manager import SessionManager
from medsta.session.service import SessionService
from tests.helpers import collect_until, upload_csv


class _FakeGateway:
    def __init__(self) -> None:
        self.last_info = ""

    async def request_structured_stream(self, schema, *, fields, input=None, info=None,
                                        instruct="", on_delta=None):
        self.last_info = info or ""
        return AnalysisPlan(
            message="方案",
            steps=[
                PlanStep(title="描述统计", method="describe", target_columns=["age"],
                         chart_type="none", params={}, rationale="数值列概览")
            ],
            options=[PlanOption(id="confirm", label="按此执行", action="confirm")],
        )


@pytest.fixture()
def service(tmp_path):
    store = LocalRecordStore(root=str(tmp_path / "records"))
    service = SessionService(agent=DiscussionAgent(gateway=_FakeGateway()),
                             record_store=store, data_root=tmp_path)
    return service


def test_manager_multiple_datasets() -> None:
    """B1: 同一会话两次上传得到两个不同 dataset_id"""
    manager = SessionManager()
    session = manager.create_session()
    df1 = pd.DataFrame({"age": [1.0, 2.0]})
    df2 = pd.DataFrame({"age": [3.0, 4.0, 5.0]})
    id1 = manager.attach_dataset(session.session_id, df=df1, name="a.csv")
    id2 = manager.attach_dataset(session.session_id, df=df2, name="b.csv")
    assert id1 != id2
    assert manager.active_data(session.session_id).df is df1  # 首个上传默认激活
    manager.activate(session.session_id, id2)
    assert manager.active_data(session.session_id).df is df2


async def test_service_chat_uses_active_dataset(service, tmp_path) -> None:
    """B2: chat 使用激活工作区的画像与数据"""
    sent, send = _collector()
    sid = service.create_session()
    service.attach_dataframe(sid, df=pd.DataFrame({"age": [1.0]}), dataset_path="a.csv")
    id2 = service.attach_dataframe(sid, df=pd.DataFrame({"age": [1.0, 2.0, 3.0, 4.0]}), dataset_path="b.csv")
    await service.handle(sid, {"type": "workspace", "dataset_id": id2}, send)
    await service.handle(sid, {"type": "chat", "content": "分析年龄"}, send)
    await service.wait_idle(sid)
    profile_events = [m for m in sent if m["type"] == "data_profile"]
    assert profile_events[-1]["profile"]["row_count"] == 4


async def test_missing_dataset_errors(service) -> None:
    """B3: 未上传 → DATA_REQUIRED；激活不存在的 dataset → INVALID_PARAM"""
    sent, send = _collector()
    sid = service.create_session()
    await service.handle(sid, {"type": "chat", "content": "分析"}, send)
    assert sent[0]["code"] == "DATA_REQUIRED"
    await service.handle(sid, {"type": "workspace", "dataset_id": "nope"}, send)
    errors = [m for m in sent if getattr(m, "get", lambda k: None)("code") == "INVALID_PARAM"]
    assert errors


def _collector():
    sent: list[dict] = []

    async def _send(message: dict) -> None:
        sent.append(message)

    return sent, _send


def test_clear_outputs_preserves_datasets(client, session_id, data_root) -> None:
    original = upload_csv(client, session_id, b"age\n25\n25\n32\n41\n")
    workspace = f"/sessions/{session_id}/workspace"
    with client.websocket_connect(f"/ws/{session_id}") as ws:
        ws.send_json({"type": "run_chain", "steps": [
            {"method": "dedupe", "target_columns": [], "chart_type": "none"},
            {"method": "describe", "target_columns": ["age"], "chart_type": "histogram"},
        ]})
        _, review = collect_until(ws, {"review_request"})
        assert review["type"] == "review_request"
        assert all(step["status"] == "success" for step in review["report"]["steps"])
        _, added = collect_until(ws, {"dataset_added"})
        ws.send_json({"type": "review", "decision": "accept"})
        _, delivered = collect_until(ws, {"delivered"})
        assert delivered["type"] == "delivered"

    session = client.app.state.service.manager.get(session_id)
    chart = session.data.artifact_dir / review["report"]["steps"][1]["artifact"]
    assert chart.is_file()
    paths = [Path(d.dataset_path) for d in session.datasets.values()]
    originals = [p.read_bytes() for p in paths]
    result = client.delete(f"{workspace}/outputs")
    assert result.status_code == 200
    seq = result.json()["outputs_cleared_seq"]
    assert seq > 0 and not chart.exists()
    assert [p.read_bytes() for p in paths] == originals
    assert client.get(f"/export/{session_id}/1?report_id={review['report']['report_id']}").status_code == 404

    restarted = TestClient(create_app(data_root=data_root))
    snapshot = restarted.get(workspace).json()
    assert snapshot["report"] is None and snapshot["outputs_cleared_seq"] == seq
    assert {d["dataset_id"]: d["profile"]["row_count"] for d in snapshot["datasets"]} == {
        original["dataset_id"]: 4, added["dataset_id"]: 3,
    }


def test_clear_busy_returns_conflict(client, session_id) -> None:
    upload_csv(client, session_id)
    workspace = f"/sessions/{session_id}/workspace"
    with client.websocket_connect(f"/ws/{session_id}") as ws:
        ws.send_json({"type": "run_chain", "steps": [
            {"method": "describe", "target_columns": ["value"], "chart_type": "histogram"},
        ]})
        _, review = collect_until(ws, {"review_request"})
        directory = client.app.state.service.manager.get(session_id).data.artifact_dir
        chart = directory / review["report"]["steps"][0]["artifact"]
        before = chart.read_bytes()
        assert client.delete(f"{workspace}/outputs").status_code == 409
        assert chart.read_bytes() == before
        assert client.get(workspace).json()["report_id"] == review["report"]["report_id"]
