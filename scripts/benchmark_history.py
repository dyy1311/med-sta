"""离线测量合成报告的恢复和工作区体积。在项目根运行 python scripts/benchmark_history.py。"""
from __future__ import annotations

import gc
import json
import statistics
import tempfile
import time
import tracemalloc
from pathlib import Path

import pandas as pd
from medsta.agents.discussion import AnalysisPlan, PlanStep
from medsta.session.service import SessionService


def measure(root: Path, sid: str, count: int) -> tuple[float, int, int, int]:
    gc.collect()
    service = SessionService(data_root=root)
    tracemalloc.start()
    try:
        start = time.perf_counter()
        restored = service.restore_all()
        elapsed_ms = 1000 * (time.perf_counter() - start)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    compact = service.workspace_snapshot(sid, compact=True)
    if sum(page["total"] for page in compact["report_pages"].values()) != count - 1:
        raise RuntimeError("报告索引不完整")
    state = service.workspace_snapshot(sid)
    if restored != 1 or len(state["previous_reports"]) != count - 1 or not state["report"]:
        raise RuntimeError("报告恢复数量与样本不一致")

    def size(payload: dict) -> int:
        return len(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())

    return elapsed_ms, peak, size(state), size(compact)


def benchmark(root: Path) -> None:
    root.mkdir()
    service = SessionService(data_root=root)
    sid = service.create_session()
    source = root / "input.csv"
    frame = pd.DataFrame({"value": range(1000)})
    frame.to_csv(source, index=False)
    dataset_id = service.attach_dataframe(sid, df=frame, dataset_path=str(source))
    step = PlanStep(title="Synthetic", method="describe", target_columns=["value"], chart_type="none")
    plan = AnalysisPlan(message="Synthetic", steps=[step])
    # 固定结果表的形状，排除统计计算、绘图和模型延迟。
    table = {"columns": ["value", "count"], "rows": [{"value": i, "count": 1} for i in range(1000)]}
    print("rounds,restore_ms,peak_python_bytes,workspace_bytes,compact_bytes")
    for n in range(1, 101):
        report = {
            "dataset_id": dataset_id, "report_id": f"{n:032x}",
            "steps": [{"method": step.method, "title": step.title, "status": "success", "table": table}],
        }
        service._save_report(sid, report, plan)
        if n in (1, 10, 100):
            samples = [measure(root, sid, n) for _ in range(3)]
            ms, peak, size, compact = map(statistics.median, zip(*samples))
            print(f"{n},{ms:.1f},{peak},{size},{compact}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        benchmark(Path(folder) / "sessions")
