"""会话内的任务占用和执行句柄。仅由同一事件循环修改。"""
from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from dataclasses import dataclass
from typing import Any

from medsta.pipeline.workflow import AnalysisWorkflow


@dataclass(frozen=True, eq=False)
class _Claim:
    cancellable: bool


class SessionRuns:
    """审阅期间保留工作流，释放后台任务。取消后的旧任务只能清理自己的登记。"""

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}
        self._claims: dict[str, _Claim] = {}
        self._active: dict[str, tuple[AnalysisWorkflow, Any]] = {}

    def task(self, sid: str) -> asyncio.Task | None:
        return self._tasks.get(sid)

    def busy(self, sid: str) -> bool:
        task = self.task(sid)
        return sid in self._claims or (task is not None and not task.done())

    def reserve(self, sid: str, *, cancellable: bool = False) -> _Claim:
        token = _Claim(cancellable)
        self._claims[sid] = token
        return token

    def release(self, sid: str, token: _Claim) -> bool:
        if self._claims.get(sid) is not token:
            return False
        del self._claims[sid]
        return True

    def start(self, sid: str, work: Coroutine[Any, Any, None]) -> asyncio.Task:
        task = asyncio.create_task(work)
        self._tasks[sid] = task
        return task

    def finish(self, sid: str) -> None:
        if self.task(sid) is asyncio.current_task():
            self._tasks.pop(sid, None)

    def cancel(self, sid: str) -> None:
        # 答疑启动前可以撤销。补绘、重试等前台操作仍可能回写，只能由调用方释放。
        claim = self._claims.get(sid)
        if claim is not None and claim.cancellable:
            self.release(sid, claim)
        task = self._tasks.pop(sid, None)
        if task is not None and not task.done():
            task.cancel()

    def bind(self, sid: str, workflow: AnalysisWorkflow, execution: Any) -> None:
        self._active[sid] = workflow, execution

    def active(self, sid: str) -> tuple[AnalysisWorkflow | None, Any]:
        return self._active.get(sid, (None, None))

    def owns(self, sid: str, execution: Any) -> bool:
        return self.active(sid)[1] is execution

    def detach(self, sid: str, *, expected: Any = None) -> tuple[AnalysisWorkflow | None, Any]:
        if expected is not None and not self.owns(sid, expected):
            return None, None
        return self._active.pop(sid, (None, None))
