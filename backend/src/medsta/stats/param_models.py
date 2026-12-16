"""每种已登记统计方法一个参数模型。

页面参数表和宿主校验都从这里出发：类型、必填、可选值、数值范围，
以及不看数据表就能判断的条件必填。列是否存在、列类型、组数仍由注册表在看到表之后检查。
以 `_` 开头的键（图表元素、执行器内部键）不属于方法参数。
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticUndefined

_FILTER_OPS = ("eq", "ne", "gt", "ge", "lt", "le", "between", "in", "isna", "notna")


def _as_bool(value: Any) -> Any:
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("true", "1", "yes"):
            return True
        if lowered in ("false", "0", "no"):
            return False
    return value


def _choice_text(value: Any) -> Any:
    """模型常把选项写成数字（如百分数 95）。类型校验之前先收成文本。"""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return value


def _choice(options: tuple[str, ...]):
    allowed = set(options)

    def _check(value: Any) -> str:
        # bool 是 int 的子类，必须先于数字分支处理
        if isinstance(value, bool):
            value = "yes" if value else "no"
        elif isinstance(value, int):
            value = str(value)
        elif isinstance(value, float) and value.is_integer():
            value = str(int(value))
        text = str(value)
        if text not in allowed:
            raise ValueError(f"取值非法：{text}（可选：{', '.join(options)}）")
        return text

    return _check


def column(description: str, *, required: bool = False) -> Any:
    """返回 Field，由类属性上的真实类型注解承接。注解位置不能写函数调用，否则 mypy 不承认。"""
    extra: Any = {"ui": "column"}
    if required:
        return Field(..., description=description, json_schema_extra=extra)
    return Field(default=None, description=description, json_schema_extra=extra)


def column_list(description: str, *, required: bool = False) -> Any:
    extra: Any = {"ui": "column_list"}
    if required:
        return Field(..., min_length=1, description=description, json_schema_extra=extra)
    return Field(default=None, description=description, json_schema_extra=extra)


def choice(options: tuple[str, ...], description: str, default: str) -> Any:
    return Field(
        default=default,
        description=description,
        json_schema_extra={"ui": "choice", "choices": list(options)},
    )


def integer(
    description: str,
    *,
    default: int | None = None,
    ge: int | None = None,
    le: int | None = None,
    required: bool = False,
) -> Any:
    extra: Any = {"ui": "integer"}
    bounds: dict[str, Any] = {}
    if ge is not None:
        bounds["ge"] = ge
    if le is not None:
        bounds["le"] = le
    if required:
        return Field(..., description=description, json_schema_extra=extra, **bounds)
    return Field(default=default, description=description, json_schema_extra=extra, **bounds)


def number(description: str, *, required: bool = False, default: float | None = None) -> Any:
    extra: Any = {"ui": "number"}
    if required:
        return Field(..., description=description, json_schema_extra=extra)
    return Field(default=default, description=description, json_schema_extra=extra)


def text(description: str) -> Any:
    return Field(default=None, description=description, json_schema_extra={"ui": "string"})


def flag(description: str, default: bool = False) -> Any:
    return Field(default=default, description=description, json_schema_extra={"ui": "boolean"})


class StatParams(BaseModel):
    """方法参数基类：空字符串视为未填，以下划线开头的键留给图表和执行器。"""

    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def blank_to_missing(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        cleaned: dict[str, Any] = {}
        for key, value in data.items():
            if isinstance(key, str) and key.startswith("_"):
                continue
            if value is None or value == "":
                continue
            field = cls.model_fields.get(key) if isinstance(key, str) else None
            extra = field.json_schema_extra if field is not None else None
            if isinstance(extra, dict) and extra.get("ui") == "boolean":
                value = _as_bool(value)
            elif isinstance(extra, dict) and extra.get("ui") == "choice":
                value = _choice_text(value)
            cleaned[key] = value
        return cleaned

    @model_validator(mode="after")
    def enforce_declared_choices(self) -> StatParams:
        """可选值写在字段的 choices 里，校验集中在这一处。"""
        for name, field in type(self).model_fields.items():
            extra = field.json_schema_extra
            if not isinstance(extra, dict):
                continue
            raw_choices = extra.get("choices")
            if not isinstance(raw_choices, list) or not raw_choices:
                continue
            value = getattr(self, name)
            if value is None:
                continue
            allowed = tuple(str(item) for item in raw_choices)
            setattr(self, name, _choice(allowed)(value))
        return self


class RowCondition(BaseModel):
    """筛选条件的一行：列、比较符、比较值。isna/notna 可以不填 value。"""

    model_config = ConfigDict(extra="ignore")
    column: str
    op: str
    value: Any = None

    @model_validator(mode="after")
    def known_op(self) -> RowCondition:
        if self.op not in _FILTER_OPS:
            raise ValueError(f"未知操作符：{self.op}（可选：{'/'.join(_FILTER_OPS)}）")
        return self


_CONDITIONS_EXTRA: Any = {"ui": "conditions"}


class DescribeParams(StatParams):
    group_by: str | None = column("分组描述所用列（可选）")


class DescriptiveStatsParams(StatParams):
    group_by: str | None = column("分组描述所用列（可选）")


class ReferenceRangeParams(StatParams):
    percentage: str = choice(("90", "95", "99"), "百分数范围（%）", "95")
    sides: str = choice(("two", "one_lower", "one_upper"), "单双侧（须由专业知识确定）", "two")
    method: str = choice(("auto", "normal", "percentile", "log_normal"), "计算方法；auto 按分布形态选择", "auto")


class OneSampleTestParams(StatParams):
    mu0: float = number("已知总体均数 μ0（必填）", required=True)
    test: str = choice(("auto", "t", "wilcoxon"), "检验方法；auto 按正态性选择", "auto")
    sides: str = choice(("two", "greater", "less"), "单双侧；须在分析前确定", "two")


class MissingReportParams(StatParams):
    group_by: str | None = column("按该列分组统计缺失（可选）")


class ImputeParams(StatParams):
    columns: list[str] | None = column_list("需要插补的列（默认取 target_columns）")
    method: str = choice(("mice", "median", "mean", "locf"), "插补方法", "mice")
    m: int = integer("MICE 插补次数（默认 20，上限 50）", default=20, ge=1, le=50)
    max_iter: int = integer("每次插补的迭代轮数（默认 10）", default=10, ge=1)
    delta: float | None = number("delta 敏感性扫描步长（可选）")


class DedupeParams(StatParams):
    columns: list[str] | None = column_list("判重依据列（可选，空=整行判重）")
    keep: str = choice(("first", "last"), "重复保留策略", "first")


class FilterRowsParams(StatParams):
    conditions: list[RowCondition] = Field(
        ...,
        min_length=1,
        description=(
            "筛选条件数组 [{column, op, value}]，"
            "op ∈ eq/ne/gt/ge/lt/le/between/in/isna/notna（多条件 AND）"
        ),
        json_schema_extra=_CONDITIONS_EXTRA,
    )


class StandardizeParams(StatParams):
    method: str = choice(("zscore", "minmax"), "标准化方法", "zscore")


class BinColumnParams(StatParams):
    method: str = choice(("quantile", "equal_width"), "分箱方法", "quantile")
    bins: int = integer("分箱数（默认 4，至少 2）", default=4, ge=2)
    output_column: str | None = text("输出列名（仅单列分箱时可用）")


class OutlierReportParams(StatParams):
    method: str = choice(("iqr", "zscore"), "识别方法", "iqr")
    k: float | None = number("IQR 法倍数（默认 1.5）")


class WinsorizeParams(StatParams):
    method: str = choice(("iqr", "percentile"), "截尾方法", "iqr")
    k: float | None = number("IQR 法倍数（默认 1.5）")
    lower_pct: float | None = number("百分位法下界（默认 1）")
    upper_pct: float | None = number("百分位法上界（默认 99）")


class NormalityTestParams(StatParams):
    """正态性检验没有方法参数，目标列在步骤上。"""


class GroupCompareParams(StatParams):
    group_column: str = column("分组列（必填，至少 2 组）", required=True)
    test: str = choice(("auto", "t", "mannwhitney"), "检验方法；auto 按正态性自动选择", "auto")
    paired: bool = flag("是否配对样本（长表按行序对齐；配对 t 检验或 Wilcoxon 符号秩生效）")


class AnovaParams(StatParams):
    group_column: str = column("分组列（必填，至少 2 组）", required=True)
    test: str = choice(("auto", "anova", "kruskal"), "检验方法；auto 按正态性自动选择", "auto")
    correction: str = choice(
        ("snk", "tukey", "dunnett", "lsd", "scheffe", "holm", "bonferroni"),
        "事后两两比较：snk 逐步检验 / tukey 全族 / dunnett 多组对一对照 / "
        "lsd 不校正 / scheffe 最保守 / holm / bonferroni",
        "snk",
    )
    control_group: str | None = text("Dunnett 的对照组组名（仅 correction=dunnett 时必填）")

    @model_validator(mode="after")
    def dunnett_needs_control(self) -> AnovaParams:
        if self.correction == "dunnett" and not str(self.control_group or "").strip():
            raise ValueError("Dunnett 事后比较必须指定 control_group（对照组组名）")
        return self


class RandomizedBlockAnovaParams(StatParams):
    group_column: str = column("处理因素列（必填）", required=True)
    block_column: str = column("区组因素列（必填）", required=True)


class ChiSquareParams(StatParams):
    row_column: str | None = column("行变量（target_columns 仅 1 个时必填）")
    col_column: str | None = column("列变量（target_columns 仅 1 个时必填）")
    correction: str = choice(("auto", "yes", "no"), "2×2 连续性校正；auto 按教材三档自动判定", "auto")
    comparison: str = choice(("all_pairs", "vs_control"), "多个样本率两两比较方式", "all_pairs")
    event_value: str | None = text("率的分子取值（如「有效」）；不填则取列联表第一列")


class FactorialAnovaParams(StatParams):
    factor_a: str = column("因素 A（必填）", required=True)
    factor_b: str = column("因素 B（必填）", required=True)
    interaction: str = choice(("yes", "no"), "是否纳入交互项", "yes")


class RepeatedMeasuresAnovaParams(StatParams):
    subject_column: str = column("受试者 ID（必填）", required=True)
    within_column: str = column("组内因素（时间/条件，必填）", required=True)


class McnemarParams(StatParams):
    row_column: str | None = column("方法 A（行变量；target_columns 仅 1 个时必填）")
    col_column: str | None = column("方法 B（列变量；target_columns 仅 1 个时必填）")


class SurvivalParams(StatParams):
    time_col: str = column("随访时间列（必填，非负）", required=True)
    event_col: str = column("事件指示列（必填，1=事件、0=删失）", required=True)
    group_col: str | None = column("分组变量（log-rank 与分组 KM 必填）")
    covariates: list[str] | None = column_list("Cox 协变量列（cox 时必填）")
    method: str = choice(("auto", "km", "logrank", "cox"), "分析方法；auto 按参数自动选择", "auto")
    test: str = choice(("logrank", "breslow"), "组间比较方法", "logrank")
    tau: float | None = number("RMST 的截断时间（默认各组最大随访最小值）")

    @model_validator(mode="after")
    def method_requirements(self) -> SurvivalParams:
        if self.method == "logrank" and not str(self.group_col or "").strip():
            raise ValueError("log-rank 检验必须指定 group_col（分组变量）")
        if self.method == "cox" and not self.covariates:
            raise ValueError("Cox 回归必须指定 covariates（至少 1 个协变量）")
        return self


class SampleSizeParams(StatParams):
    design: str = choice(
        ("one_mean", "two_means", "paired_means", "two_proportions", "anova", "correlation"),
        "设计类型",
        "two_means",
    )
    solve: str = choice(("n", "power"), "求解目标：n 求样本量 / power 求效能", "n")
    effect_size: float | None = number("标准化效应量（d/f/h 或 Fisher z）；缺失时用 delta/sigma 换算")
    delta: float | None = number("最小临床意义差值（可选）")
    sigma: float | None = number("标准差（可选，与 delta 配合）")
    alpha: float = number("检验水准（默认 0.05）", default=0.05)
    power: float = number("目标检验效能（默认 0.8）", default=0.8)
    n: int | None = integer("每组样本量（solve=power 时必填）")
    ratio: float = number("两组样本量比（默认 1）", default=1.0)
    k_groups: int = integer("方差分析的组数（默认 3）", default=3)


class CorrelationParams(StatParams):
    method: str = choice(
        ("pearson", "spearman", "kendall"),
        "相关系数类型：Pearson 要求双变量正态；Spearman 用于单调关系；Kendall 用于有序数据且 ties 较多",
        "pearson",
    )


class RegressionParams(StatParams):
    target: str = column("结局变量（数值列，必填）", required=True)
    features: list[str] = column_list("自变量列表（必填，非空）", required=True)


class LogisticRegressionParams(StatParams):
    target: str = column("二分类结局（0/1，必填）", required=True)
    features: list[str] = column_list("自变量列表（必填，非空）", required=True)


class TimeseriesForecastParams(StatParams):
    forecast_n: int = integer("预测期数（默认 5）", default=5, ge=1)


class LeveneParams(StatParams):
    group_column: str = column("分组列（必填，至少 2 组）", required=True)


class AggregateTableParams(StatParams):
    group_column: str = column("分组列（必填）", required=True)
    agg: str = choice(
        ("mean", "median", "count", "sum", "std", "min", "max"),
        "聚合方式",
        "mean",
    )


PARAM_MODELS: dict[str, type[StatParams]] = {
    "describe": DescribeParams,
    "descriptive_stats": DescriptiveStatsParams,
    "reference_range": ReferenceRangeParams,
    "one_sample_test": OneSampleTestParams,
    "missing_report": MissingReportParams,
    "impute": ImputeParams,
    "dedupe": DedupeParams,
    "filter_rows": FilterRowsParams,
    "standardize": StandardizeParams,
    "bin_column": BinColumnParams,
    "outlier_report": OutlierReportParams,
    "winsorize": WinsorizeParams,
    "normality_test": NormalityTestParams,
    "group_compare": GroupCompareParams,
    "anova": AnovaParams,
    "randomized_block_anova": RandomizedBlockAnovaParams,
    "chi_square": ChiSquareParams,
    "factorial_anova": FactorialAnovaParams,
    "repeated_measures_anova": RepeatedMeasuresAnovaParams,
    "mcnemar_test": McnemarParams,
    "survival_analysis": SurvivalParams,
    "sample_size": SampleSizeParams,
    "correlation": CorrelationParams,
    "regression": RegressionParams,
    "logistic_regression": LogisticRegressionParams,
    "timeseries_forecast": TimeseriesForecastParams,
    "levene_test": LeveneParams,
    "aggregate_table": AggregateTableParams,
}


def catalog_params(model: type[BaseModel]) -> list[dict]:
    """把模型字段投影成页面参数表：名称、类型、必填、可选值、默认值、说明。"""
    rows: list[dict] = []
    for name, field in model.model_fields.items():
        extra = field.json_schema_extra if isinstance(field.json_schema_extra, dict) else {}
        default = None if field.default is PydanticUndefined else field.default
        raw_choices = extra.get("choices")
        choices = list(raw_choices) if isinstance(raw_choices, list) else []
        rows.append(
            {
                "name": name,
                "type": str(extra.get("ui") or "string"),
                "required": field.is_required(),
                "description": field.description or "",
                "choices": choices,
                "default": default,
            }
        )
    return rows
