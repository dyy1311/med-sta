"""会话事件流（035）：出站帧单调 seq + 追加落盘 `events.jsonl`。

断线重连时按 `last_seq` 补发缺口帧（原帧原 seq）。落盘失败降级为仅投递
（日志缺失只影响回放完整性，不阻塞实时会话）；损坏行在读取时跳过。

IO 策略（审查修复）：常规路径只做 O(1) 追加，不再每帧全量回读+重写
整个日志；行数由内存计数器维护（首次访问时从落盘文件回填）。超过
`EVENT_LOG_MAX_LINES` 时原子轮转：尾部一半写入 tmp 后 `os.replace`，
崩溃不会截断日志。
"""
from __future__ import annotations

import json
import os
import pathlib

EVENT_LOG_MAX_LINES = 2000  # 轮转：超过该行数时保留尾部一半
_REVIEW_FIELDS = ("multiplicity_warning", "strategy", "method_note", "chart_error")


class EventLog:
    """每会话一份事件日志：`<root>/<session_id>/events.jsonl`，一行一帧。"""

    def __init__(self, root: str | pathlib.Path) -> None:
        self._root = pathlib.Path(root)
        self._counters: dict[str, int] = {}
        self._line_counts: dict[str, int] = {}

    def _file(self, session_id: str) -> pathlib.Path:
        return self._root / session_id / "events.jsonl"

    def latest_seq(self, session_id: str) -> int:
        """惰性恢复：首次访问时从落盘文件读取最大 seq（重启后续接不回退）。"""
        if session_id not in self._counters:
            maximum = 0
            lines = 0
            path = self._file(session_id)
            if path.is_file():
                try:
                    for line in path.read_text(encoding="utf-8").splitlines():
                        try:
                            frame = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(frame, dict):
                            continue
                        lines += 1
                        seq = frame.get("seq")
                        if isinstance(seq, int) and seq > maximum:
                            maximum = seq
                except OSError:
                    pass
            # 工作区快照在工作线程读取，不能覆盖并发提交时已推进的序号。
            self._line_counts.setdefault(session_id, lines)
            self._counters.setdefault(session_id, maximum)
        return self._counters[session_id]

    def restore_floor(self, session_id: str, seq: int) -> None:
        """日志缺失或截断时，不能重用已确认清空前的事件编号。"""
        self._counters[session_id] = max(self.latest_seq(session_id), seq)

    def commit(self, session_id: str, message: dict) -> dict:
        """分配 seq、落盘并返回完整帧；落盘失败静默降级（投递优先）。"""
        seq = self.latest_seq(session_id) + 1
        self._counters[session_id] = seq
        frame = {**message, "seq": seq}
        try:
            path = self._file(session_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as out:
                out.write(json.dumps(frame, ensure_ascii=False, default=str) + "\n")
            count = self._line_counts.get(session_id, 0) + 1
            self._line_counts[session_id] = count
            if count > EVENT_LOG_MAX_LINES:
                self._rotate(path, session_id)
        except OSError:
            pass
        return frame

    def _rotate(self, path: pathlib.Path, session_id: str) -> None:
        """原子轮转：保留尾部一半，tmp 写入后 os.replace（崩溃不截断日志）。"""
        with open(path, encoding="utf-8") as existing:
            lines = existing.readlines()
        lines = lines[len(lines) // 2 :]
        tmp = path.with_suffix(".jsonl.tmp")
        with open(tmp, "w", encoding="utf-8") as out:
            out.writelines(lines)
        os.replace(tmp, path)
        self._line_counts[session_id] = len(lines)

    def read_after(
        self, session_id: str, last_seq: int, *, compact: bool = False, latest_id: str | None = None
    ) -> list[dict]:
        """按原序号回放。历史审阅卡保留方法依据和提醒，省略明细数据。"""
        frames: list[dict] = []
        pending: list[dict] = []
        try:
            with self._file(session_id).open("rb") as stream:
                for line in stream:
                    try:
                        frame = json.loads(line)
                    except ValueError:
                        continue
                    seq = frame.get("seq") if isinstance(frame, dict) else None
                    if not isinstance(seq, int) or seq <= last_seq:
                        continue
                    if compact:
                        if frame.get("type") == "step_result":
                            pending.append(frame.get("step"))
                        if frame.get("type") in {"review_request", "delivered"}:
                            report = frame.get("report") or {}
                            if report.get("report_id") and report["report_id"] != latest_id:
                                for step in [*pending, *report.get("steps", [])]:
                                    if isinstance(step, dict):
                                        step.pop("table", None)
                                        result = step.pop("result", None)
                                        if isinstance(result, dict):
                                            step["result"] = {k: result[k] for k in _REVIEW_FIELDS if k in result}
                                frame["summary_only"] = True
                            pending.clear()
                    frames.append(frame)
        except OSError:
            pass
        return frames
