"""独立归档须能被工作区表格和文件导出同时读取。"""
import pytest

from medsta.session.history import ReportHistory
from medsta.session.persistence import SessionStore

STEP = {"title": "描述", "method": "describe"}
TABLE = {"columns": ["mean"], "rows": [{"mean": 0}]}


@pytest.mark.parametrize("bad_step", [
    {},
    {**STEP, "table": {"rows": [{"mean": 0}]}},
    {**STEP, "table": {**TABLE, "rows": [None]}},
    {**STEP, "table": {**TABLE, "columns": "mean"}},
])
def test_invalid_step_in_json_archive_skips_only_that_report(tmp_path, bad_step):
    store = SessionStore(tmp_path)
    history = ReportHistory(store)
    latest = {"report_id": "latest", "steps": [STEP]}
    for rid, step in [("damaged", bad_step), ("valid", {**STEP, "table": TABLE})]:
        path = tmp_path / "session" / "reports" / f"{rid}.json"
        assert store.save_json(path, {"report": {"report_id": rid, "steps": [step]}})
    history.restore("session", {"archived_report_ids": ["damaged", "valid"]}, latest, None)
    assert list(history.by_id["session"]) == ["valid", "latest"]
    assert history.previous("session")[0]["steps"][0]["table"] == TABLE
