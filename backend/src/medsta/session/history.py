"""按会话和报告编号保存执行结果。快照持有最新轮，旧轮只在被替换时落盘。"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from pydantic import BaseModel

from medsta.agents.discussion import AnalysisPlan
from medsta.pipeline.executor import ExecutionReport
from medsta.session.persistence import SessionStore

logger = logging.getLogger(__name__)


class _SavedTable(BaseModel):
    columns: list[str]
    rows: list[dict]


def validate_report(report: object) -> dict:
    if (
        not isinstance(report, dict)
        or not isinstance(report.get("steps"), list)
        or not isinstance(report.get("report_id", ""), str)
        or not isinstance(report.get("dataset_id", ""), str)
    ):
        raise ValueError("报告结构无效")
    # 按执行器契约校验，但保留原字典中的来源、补绘样式和解读等扩展字段。
    for step in ExecutionReport.model_validate(report).steps:
        if step.table is not None:
            _SavedTable.model_validate(step.table)
    return report


class ReportHistory:
    """在内存中维护执行顺序，独立的归档损坏只影响对应轮次。"""

    def __init__(self, store: SessionStore) -> None:
        self._store = store
        self.latest: dict[str, dict] = {}
        self.by_id: dict[str, dict[str, dict]] = {}
        self._plans: dict[str, dict[str, AnalysisPlan]] = {}

    def plan(self, sid: str, report: dict) -> AnalysisPlan | None:
        return self._plans.get(sid, {}).get(report.get("report_id", ""))

    def previous(self, sid: str) -> list[dict]:
        current = self.latest.get(sid)
        return [item for item in list(self.by_id.get(sid, {}).values()) if item is not current]

    def _directory(self, sid: str) -> Path:
        return self._store.path_for(sid).parent / "reports"

    def _path(self, sid: str, rid: str) -> Path:
        if not isinstance(rid, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", rid):
            raise ValueError("报告编号无效")
        return self._directory(sid) / f"{rid}.json"

    def _entry(self, sid: str, report: dict) -> dict:
        plan = self.plan(sid, report)
        return {"report": report, "report_plan": plan.model_dump() if plan else None}

    def snapshot_fields(self, sid: str) -> dict:
        current = self.latest.get(sid)
        return {
            **(self._entry(sid, current) if current else {"report": None, "report_plan": None}),
            "archived_report_ids": [item["report_id"] for item in self.previous(sid)],
        }

    def _index(self, sid: str, report: dict, plan: AnalysisPlan | None) -> None:
        rid = report["report_id"]
        self.by_id.setdefault(sid, {})[rid] = report
        if plan is not None:
            self._plans.setdefault(sid, {})[rid] = plan

    def save(self, sid: str, report: dict, plan: AnalysisPlan) -> None:
        previous = self.latest.get(sid)
        if previous and previous.get("report_id") and previous["report_id"] != report["report_id"]:
            # 补绘、重试仍属于同一轮。新报告到达后再归档上一轮的最终版本。
            try:
                path = self._path(sid, previous["report_id"])
                if not self._store.save_json(path, self._entry(sid, previous)):
                    logger.warning("历史报告写入失败，会话 %s 本轮仅内存可用", sid[:8])
            except ValueError:
                logger.warning("会话 %s 历史报告编号无效", sid[:8])
        self._index(sid, report, plan.model_copy(deep=True))
        self.latest[sid] = report

    def restore(self, sid: str, snapshot: dict, latest: dict, plan: AnalysisPlan | None) -> None:
        ids = snapshot.get("archived_report_ids")
        for rid in ids if isinstance(ids, list) else []:
            if rid == latest["report_id"]:
                continue
            try:
                entry = json.loads(self._path(sid, rid).read_text(encoding="utf-8"))
                if not isinstance(entry, dict):
                    raise ValueError("历史条目无效")
                report = validate_report(entry.get("report"))
                if report.get("report_id") != rid:
                    raise ValueError("历史编号不匹配")
                raw = entry.get("report_plan")
                saved_plan = AnalysisPlan.model_validate(raw) if raw is not None else None
            except (OSError, ValueError) as exc:
                logger.warning("跳过会话 %s 的历史报告 (%s)", sid[:8], type(exc).__name__)
                continue
            self._index(sid, report, saved_plan)
        self._index(sid, latest, plan)
        self.latest[sid] = latest

    def drop(self, sid: str, *, clear_files: bool = False) -> None:
        if clear_files:
            for path in self._directory(sid).glob("*.json"):
                path.unlink(missing_ok=True)
        self.latest.pop(sid, None)
        self.by_id.pop(sid, None)
        self._plans.pop(sid, None)
