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


def _summary(report: dict) -> dict:
    steps = report["steps"]
    return {
        "report_id": report["report_id"],
        "dataset_id": report.get("dataset_id", ""),
        "title": steps[0].get("title", "")[:120] if steps else "",
    }


def _page(items: list[dict], before: str | None, limit: int) -> dict:
    end = len(items)
    if before is not None:
        end = next((i for i, item in enumerate(items) if item["report_id"] == before), -1)
        if end < 0:
            raise KeyError(before)
    start = max(0, end - limit)
    return {"items": items[start:end], "total": len(items),
            "next_before": items[start]["report_id"] if start else None}


class ReportHistory:
    """按生成顺序索引摘要。仅保留末轮和写盘失败的完整结果。"""

    def __init__(self, store: SessionStore) -> None:
        self._store = store
        self.latest: dict[str, dict] = {}
        self.by_id: dict[str, dict[str, dict]] = {}
        self._resident: dict[str, dict[str, tuple[dict, AnalysisPlan | None]]] = {}

    def _directory(self, sid: str) -> Path:
        return self._store.path_for(sid).parent / "reports"

    def _path(self, sid: str, rid: str) -> Path:
        if not isinstance(rid, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", rid):
            raise ValueError("报告编号无效")
        return self._directory(sid) / f"{rid}.json"

    def _read(self, sid: str, rid: str) -> tuple[dict, AnalysisPlan | None] | None:
        try:
            entry = json.loads(self._path(sid, rid).read_text(encoding="utf-8"))
            if not isinstance(entry, dict):
                raise ValueError("历史条目无效")
            report = validate_report(entry.get("report"))
            if report.get("report_id") != rid:
                raise ValueError("历史编号不匹配")
            raw = entry.get("report_plan")
            return report, AnalysisPlan.model_validate(raw) if raw is not None else None
        except (OSError, ValueError) as exc:
            logger.warning("跳过会话 %s 的历史报告 (%s)", sid[:8], type(exc).__name__)
            return None

    def lookup(self, sid: str, rid: str) -> tuple[dict, AnalysisPlan | None] | None:
        summary = self.by_id.get(sid, {}).get(rid)
        if summary is None:
            return None
        entry = self._resident.get(sid, {}).get(rid) or self._read(sid, rid)
        if entry and entry[0].get("dataset_id", "") == summary["dataset_id"]:
            return entry
        return None

    def plan(self, sid: str, report: dict) -> AnalysisPlan | None:
        entry = self.lookup(sid, report.get("report_id", ""))
        return entry[1] if entry else None

    def _summaries(self, sid: str) -> list[dict]:
        current = self.latest.get(sid, {}).get("report_id")
        return [r for r in list(self.by_id.get(sid, {}).values()) if r["report_id"] != current]

    def previous(self, sid: str) -> list[dict]:
        return [entry[0] for item in self._summaries(sid) if (entry := self.lookup(sid, item["report_id"]))]

    def pages(self, sid: str) -> dict:
        groups: dict[str, list[dict]] = {}
        for item in self._summaries(sid):
            groups.setdefault(item["dataset_id"], []).append(item)
        return {key: _page(items, None, 10) for key, items in groups.items()}

    def page(self, sid: str, dataset_id: str, before: str | None, limit: int) -> dict:
        items = [item for item in self._summaries(sid) if item["dataset_id"] == dataset_id]
        return _page(items, before, limit)

    def _entry(self, sid: str, report: dict) -> dict:
        plan = self.plan(sid, report)
        return {"report": report, "report_plan": plan.model_dump() if plan else None}

    def snapshot_fields(self, sid: str) -> dict:
        current = self.latest.get(sid)
        summaries = self._summaries(sid)
        return {
            **(self._entry(sid, current) if current else {"report": None, "report_plan": None}),
            "archived_report_ids": [item["report_id"] for item in summaries],
            "report_summaries": summaries,
        }

    def _index_latest(self, sid: str, report: dict, plan: AnalysisPlan | None) -> None:
        rid = report["report_id"]
        self._resident.setdefault(sid, {})[rid] = report, plan
        self.by_id.setdefault(sid, {})[rid] = _summary(report)
        self.latest[sid] = report

    def save(self, sid: str, report: dict, plan: AnalysisPlan) -> None:
        previous = self.latest.get(sid)
        if previous and previous.get("report_id") and previous["report_id"] != report["report_id"]:
            rid = previous["report_id"]
            try:
                if self._store.save_json(self._path(sid, rid), self._entry(sid, previous)):
                    self._resident[sid].pop(rid, None)
                else:
                    logger.warning("历史报告写入失败，会话 %s 本轮仅内存可用", sid[:8])
            except ValueError:
                logger.warning("会话 %s 历史报告编号无效", sid[:8])
        self._index_latest(sid, report, plan.model_copy(deep=True))

    def restore(self, sid: str, snapshot: dict, latest: dict, plan: AnalysisPlan | None) -> None:
        ids = snapshot.get("archived_report_ids")
        summaries = snapshot.get("report_summaries")
        index = self.by_id.setdefault(sid, {})
        for i, rid in enumerate(ids if isinstance(ids, list) else []):
            if not isinstance(rid, str) or rid == latest["report_id"]:
                continue
            item = summaries[i] if isinstance(summaries, list) and i < len(summaries) else None
            if (isinstance(item, dict) and item.get("report_id") == rid
                    and isinstance(item.get("title"), str) and isinstance(item.get("dataset_id"), str)):
                index[rid] = item
            elif entry := self._read(sid, rid):
                # 0.2 快照仅有编号。下一次保存写入摘要，后续启动无需读取归档正文。
                index[rid] = _summary(entry[0])
        self._index_latest(sid, latest, plan)

    def drop(self, sid: str, *, clear_files: bool = False) -> None:
        self.latest.pop(sid, None)
        self.by_id.pop(sid, None)
        self._resident.pop(sid, None)
        if clear_files:
            for path in self._directory(sid).glob("*.json"):
                path.unlink(missing_ok=True)
