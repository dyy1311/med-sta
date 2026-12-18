"""生成五组等量的合成样本。Generate a deterministic five-group test fixture."""
from __future__ import annotations

import pathlib

import pandas as pd

TARGET = pathlib.Path(__file__).resolve().parents[1] / "backend/tests/fixtures/baseline_sample.csv"


def synthetic_baseline() -> pd.DataFrame:
    """Use only calculated values. Each group has 12 observations."""
    rows = []
    for group in range(5):
        for i, offset in enumerate((-12, -8, -6, -4, -3, -1, 1, 3, 4, 6, 8, 12)):
            rows.append({
                "序号": len(rows) + 1,
                "手术方式": group,
                "年龄": 38 + 4 * group + offset,
                "性别": i % 2,
                "术前JOA评分": 6 + (i + group) % 10,
                "是否有空洞": int((i + group) % 5 < 2),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    synthetic_baseline().to_csv(TARGET, index=False, encoding="utf-8-sig", lineterminator="\n")
    print(f"已生成合成样例 / Synthetic fixture written to {TARGET}")
