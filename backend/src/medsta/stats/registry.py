"""统计工具注册表：模型提示、前端披露、宿主校验、执行派发的唯一真相源。

ToolSpec 决定「方法能做什么、需要什么参数、能画什么图」；
PlanStep 只携带模型的选择，宿主在此校验后才执行——缺参不会走到实现体，
从而消除 KeyError 类崩溃。
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import cached_property
from typing import Any

import pandas as pd
from pydantic import BaseModel, ValidationError

from medsta.errors import ErrorCode
from medsta.stats import cleaning, descriptive, inference, methods, survival
from medsta.stats import impute as impute_tool
from medsta.stats.notes import METHOD_NOTES
from medsta.stats.param_models import PARAM_MODELS, catalog_params
from medsta.stats.plotting import render_chart

CHART_TYPES = (
    "histogram", "boxplot", "violin", "scatter", "line",
    "bar", "grouped_bar", "pie", "heatmap", "qq_plot", "residual_plot",
    "survival_curve", "none",
)


class ToolIssue(BaseModel):
    """结构化校验问题：code 用于前端分类，hint 用于修复建议。"""

    code: str
    message: str
    hint: str = ""
    step_index: int | None = None


@dataclass(frozen=True)
class ToolSpec:
    name: str
    title: str
    category: str
    description: str
    params_model: type[BaseModel]
    charts: tuple[str, ...]
    handler: Callable[[pd.DataFrame, Any, dict], dict]
    min_rows: int = 3
    group_param: str | None = None  # 需要分组的方法：分组参数名
    accepts: tuple[str, ...] = ()   # 目标列可接受的变量类型（空=不限）
    task: str = ""  # sta_task：描述/关联/因果/预测/决策
    applicability: str = ""  # 适用条件（显式依据，进目录与模型上下文）
    slots: tuple[str, ...] = ()  # 语义槽位：group_col/value_col/agg…
    # 目标列由参数承载时（如 regression/logistic 的 params.target），target_columns 可留空
    target_param: str | None = None

    def param(self, name: str) -> dict | None:
        return next((item for item in catalog_params(self.params_model) if item["name"] == name), None)


_CATEGORY_DESCRIBE = "描述与质检"
_CATEGORY_COMPARE = "组间比较"
_CATEGORY_MODEL = "关联与预测"
_CATEGORY_DESIGN = "研究设计"
_CATEGORY_CLEAN = "数据清洗"

# 允许 target_columns 为空的工具：设计期工具不处理数据列；
# 清洗工具 dedupe/filter_rows 的作用列在 params 内声明（045）；
# missing_report/aggregate_table 作用于整表或由 params 指定分组/取值列
_NO_TARGET_TOOLS = {
    "sample_size",
    "dedupe",
    "filter_rows",
    "missing_report",
    "aggregate_table",
}

_REGISTRY: dict[str, ToolSpec] = {
    "describe": ToolSpec(
        name="describe",
        title="描述性统计",
        category=_CATEGORY_DESCRIBE,
        description=(
            "输出数值列的 n/均值/中位数/四分位/极值，可按分组列分层描述"
            "（标准差、CV 与几何均数见 descriptive_stats）"
        ),
        params_model=PARAM_MODELS["describe"],
        charts=("histogram", "boxplot", "violin", "pie"),
        handler=methods.describe,
    ),
    "descriptive_stats": ToolSpec(
        name="descriptive_stats",
        title="统计描述（按分布选指标）",
        category=_CATEGORY_DESCRIBE,
        description=(
            "逐列输出 n/均值/标准差/变异系数/中位数/四分位/IQR/极差/众数/偏度/几何均数，"
            "并判定分布形态推荐报告方式（x̄±s、M(P25~P75) 或 G）"
        ),
        params_model=PARAM_MODELS["descriptive_stats"],
        charts=("histogram", "boxplot", "violin"),
        handler=descriptive.descriptive_stats,
    ),
    "reference_range": ToolSpec(
        name="reference_range",
        title="医学参考值范围",
        category=_CATEGORY_DESCRIBE,
        description="正态法/百分位数法/对数正态法计算 90/95/99 医学参考值范围，支持双侧与单侧",
        params_model=PARAM_MODELS["reference_range"],
        charts=(),
        handler=descriptive.reference_range,
        accepts=("continuous",),
    ),
    "one_sample_test": ToolSpec(
        name="one_sample_test",
        title="单样本检验",
        category=_CATEGORY_COMPARE,
        description=(
            "样本均数与已知总体均数 μ0 比较：t 检验或 Wilcoxon 符号秩，"
            "输出均数差与置信区间（教材 §7-1）"
        ),
        params_model=PARAM_MODELS["one_sample_test"],
        charts=("histogram", "boxplot"),
        handler=inference.one_sample_test,
        accepts=("continuous",),
    ),
    "missing_report": ToolSpec(
        name="missing_report",
        title="缺失数据报告",
        category=_CATEGORY_DESCRIBE,
        description="逐列缺失数与缺失率（可按分组），用于缺失机制判定（MCAR/MAR/MNAR）",
        params_model=PARAM_MODELS["missing_report"],
        charts=(),
        handler=methods.missing_report,
    ),
    "impute": ToolSpec(
        name="impute",
        title="缺失值插补",
        category=_CATEGORY_DESCRIBE,
        description=(
            "MICE 链式方程插补（m 次取均值 + 插补间方差），或均值/中位数/LOCF（仅敏感性）；"
            "MICE 会产出可继续分析的插补数据集"
        ),
        params_model=PARAM_MODELS["impute"],
        charts=(),
        handler=impute_tool.impute,
        accepts=("continuous",),
    ),
    "dedupe": ToolSpec(
        name="dedupe",
        title="重复行去重",
        category=_CATEGORY_CLEAN,
        description=(
            "整行或按指定列去重（keep=first/last 保留首次/末次出现）；"
            "有重复时产出可继续分析的清洗数据集"
        ),
        params_model=PARAM_MODELS["dedupe"],
        charts=(),
        handler=cleaning.dedupe,
        min_rows=1,
    ),
    "filter_rows": ToolSpec(
        name="filter_rows",
        title="按条件筛选行",
        category=_CATEGORY_CLEAN,
        description="conditions 多条件 AND 筛选子集，产出可继续分析的清洗数据集",
        params_model=PARAM_MODELS["filter_rows"],
        charts=(),
        handler=cleaning.filter_rows,
        min_rows=1,
    ),
    "standardize": ToolSpec(
        name="standardize",
        title="标准化",
        category=_CATEGORY_CLEAN,
        description="z-score（默认）或 min-max 标准化：列内变换、列名不变，产出清洗数据集",
        params_model=PARAM_MODELS["standardize"],
        charts=(),
        handler=cleaning.standardize,
        accepts=("continuous",),
        min_rows=2,
    ),
    "bin_column": ToolSpec(
        name="bin_column",
        title="连续变量分箱",
        category=_CATEGORY_CLEAN,
        description=(
            "等频（默认）或等宽分箱为等级变量：新增 {col}_bin 列（整数箱号 1..k），"
            "产出清洗数据集"
        ),
        params_model=PARAM_MODELS["bin_column"],
        charts=(),
        handler=cleaning.bin_column,
        accepts=("continuous",),
    ),
    "outlier_report": ToolSpec(
        name="outlier_report",
        title="异常值识别",
        category=_CATEGORY_CLEAN,
        description=(
            "逐列识别异常值：IQR 法（k 可调，默认 1.5）或 z-score 3σ 法；"
            "仅报告不改动数据"
        ),
        params_model=PARAM_MODELS["outlier_report"],
        charts=(),
        handler=cleaning.outlier_report,
        accepts=("continuous",),
        min_rows=4,
    ),
    "winsorize": ToolSpec(
        name="winsorize",
        title="异常值截尾",
        category=_CATEGORY_CLEAN,
        description=(
            "把界外值截到边界（IQR 法默认 k=1.5，或百分位法默认 1%/99%），"
            "产出清洗数据集"
        ),
        params_model=PARAM_MODELS["winsorize"],
        charts=(),
        handler=cleaning.winsorize,
        accepts=("continuous",),
        min_rows=4,
    ),
    "normality_test": ToolSpec(
        name="normality_test",
        title="正态性检验",
        category=_CATEGORY_DESCRIBE,
        description="Shapiro-Wilk 正态性检验，输出 W 统计量、p 值与是否满足正态",
        params_model=PARAM_MODELS["normality_test"],
        charts=("qq_plot", "histogram"),
        handler=methods.normality_test,
        accepts=("continuous",),
    ),
    "group_compare": ToolSpec(
        name="group_compare",
        title="两组比较",
        category=_CATEGORY_COMPARE,
        description="两组连续变量比较：t 检验或 Mann-Whitney U，输出效应量 Cohen's d 与均数差 95%CI",
        params_model=PARAM_MODELS["group_compare"],
        charts=("boxplot", "violin"),
        handler=methods.group_compare,
        group_param="group_column",
        accepts=("continuous",),
    ),
    "anova": ToolSpec(
        name="anova",
        title="多组比较",
        category=_CATEGORY_COMPARE,
        description="多组连续变量比较：单因素 ANOVA 或 Kruskal-Wallis，输出效应量",
        params_model=PARAM_MODELS["anova"],
        charts=("boxplot", "grouped_bar", "violin"),
        handler=methods.anova,
        group_param="group_column",
        accepts=("continuous",),
    ),
    "randomized_block_anova": ToolSpec(
        name="randomized_block_anova",
        title="随机区组方差分析",
        category=_CATEGORY_COMPARE,
        description=(
            "随机区组设计的处理效应与区组效应检验：SS总=SS处理+SS区组+SS误差，"
            "输出两张 F 检验与误差均方（教材 §8-3）"
        ),
        params_model=PARAM_MODELS["randomized_block_anova"],
        charts=("boxplot", "grouped_bar"),
        handler=inference.randomized_block_anova,
        group_param="group_column",
        accepts=("continuous",),
    ),
    "chi_square": ToolSpec(
        name="chi_square",
        title="卡方检验",
        category=_CATEGORY_COMPARE,
        description="两个分类变量的关联检验，输出 Cramér's V；2×2 时附 OR",
        params_model=PARAM_MODELS["chi_square"],
        charts=("grouped_bar", "heatmap"),
        handler=methods.chi_square,
        accepts=("categorical", "ordinal"),
    ),
    "factorial_anova": ToolSpec(
        name="factorial_anova",
        title="析因设计方差分析",
        category=_CATEGORY_COMPARE,
        description=(
            "两因素（A、B）及 A×B 交互的方差分析：平衡设计按 SS总=SS(A)+SS(B)+SS(AB)+SS误差 分解，"
            "不平衡设计用 Type II 平方和"
        ),
        params_model=PARAM_MODELS["factorial_anova"],
        charts=("grouped_bar", "boxplot"),
        handler=inference.factorial_anova,
        accepts=("continuous",),
    ),
    "repeated_measures_anova": ToolSpec(
        name="repeated_measures_anova",
        title="重复测量方差分析",
        category=_CATEGORY_COMPARE,
        description=(
            "单因素重复测量：SS总=SS时间+SS受试者+SS误差；要求每受试者×时间点恰 1 个观测，"
            "本实现未做球形性校正"
        ),
        params_model=PARAM_MODELS["repeated_measures_anova"],
        charts=("line", "boxplot"),
        handler=inference.repeated_measures_anova,
        accepts=("continuous",),
        applicability="每个受试者在每个时间点恰有 1 个观测；未做球形性校正，违反球形假设时需谨慎",
    ),
    "mcnemar_test": ToolSpec(
        name="mcnemar_test",
        title="配对四格表 McNemar 检验",
        category=_CATEGORY_COMPARE,
        description=(
            "配对设计两个二分类变量比较：χ²=(b−c)²/(b+c)，b+c<40 用校正公式；"
            "只考察不一致格，不能转为独立样本卡方（教材 §9-2）"
        ),
        params_model=PARAM_MODELS["mcnemar_test"],
        charts=("grouped_bar",),
        handler=inference.mcnemar_test,
        accepts=("categorical", "ordinal"),
    ),
    "survival_analysis": ToolSpec(
        name="survival_analysis",
        title="生存分析",
        category=_CATEGORY_COMPARE,
        description=(
            "时间-事件资料：Kaplan-Meier 曲线与中位生存期、log-rank/Breslow 组间比较、"
            "Cox 比例风险回归（HR 与 95%CI）、RMST（教材 §14）"
        ),
        params_model=PARAM_MODELS["survival_analysis"],
        charts=("survival_curve",),
        handler=survival.survival_analysis,
        accepts=("continuous",),
        target_param="time_col",
    ),
    "sample_size": ToolSpec(
        name="sample_size",
        title="样本量与检验效能",
        category=_CATEGORY_DESIGN,
        description=(
            "设计期工具：单样本、两独立均数、配对均数、两独立率、单因素方差分析、相关六种设计，"
            "支持「给定参数求样本量」与「给定样本量求效能」双向求解；不需要数据列"
        ),
        params_model=PARAM_MODELS["sample_size"],
        charts=(),
        handler=inference.sample_size,
        min_rows=0,
    ),
    "correlation": ToolSpec(
        name="correlation",
        title="相关性分析",
        category=_CATEGORY_MODEL,
        description="Pearson/Spearman/Kendall 相关矩阵与两两 p 值（至少 2 个数值列）",
        params_model=PARAM_MODELS["correlation"],
        charts=("heatmap", "scatter"),
        handler=methods.correlation,
        accepts=("continuous",),
    ),
    "regression": ToolSpec(
        name="regression",
        title="线性回归",
        category=_CATEGORY_MODEL,
        description="OLS 线性回归：R²、系数 95%CI 与 p 值",
        params_model=PARAM_MODELS["regression"],
        charts=("residual_plot", "scatter"),
        handler=methods.regression,
        accepts=("continuous",),
        target_param="target",
    ),
    "logistic_regression": ToolSpec(
        name="logistic_regression",
        title="Logistic 回归",
        category=_CATEGORY_MODEL,
        description="二分类结局的 Logistic 回归：OR 及 95%CI、准确率、AUC",
        params_model=PARAM_MODELS["logistic_regression"],
        charts=("bar", "grouped_bar"),
        handler=methods.logistic_regression,
        target_param="target",
    ),
    "timeseries_forecast": ToolSpec(
        name="timeseries_forecast",
        title="时间序列预测",
        category=_CATEGORY_MODEL,
        description="线性趋势拟合与外推预测（短期），输出斜率、R² 与预测值",
        params_model=PARAM_MODELS["timeseries_forecast"],
        charts=("line",),
        handler=methods.timeseries_forecast,
        accepts=("continuous",),
    ),
}

_TASK_META = {
    "describe": ("描述", "任何分析的第一步：数值/类别列的分布概览，可按分组对比基线特征"),
    "descriptive_stats": ("描述", "需要完整描述并判断分布形态时使用：比 describe 多标准差、变异系数、几何均数与 IQR"),
    "reference_range": ("描述", "临床参考值范围估计：须明确单双侧与百分数；偏态资料用百分位数法"),
    "one_sample_test": ("关联", "样本均数与已知总体均数 μ0 比较；需提供 μ0，单双侧须分析前确定"),
    "randomized_block_anova": ("关联", "随机区组设计：同一区组内条件相近，需分离区组效应；要求每单元 1 个观测"),
    "mcnemar_test": ("关联", "配对设计的两个二分类变量比较（同一对象两种方法）；不能当作独立样本卡方"),
    "factorial_anova": ("关联", "两个分类因素对连续结局的影响：需同时看主效应与交互；交互显著时主效应不可直接解释"),
    "repeated_measures_anova": ("关联", "同一对象多个时间点/条件的比较：需长表且每受试者×时间点唯一；未做球形性校正"),
    "sample_size": ("设计", "研究开始前：给定效应量与目标效能求样本量，或评估现有样本的检验效能；不需要数据"),
    "survival_analysis": ("预测", "随访资料：结局是「事件发生时间」且含删失，不能按普通均值比较处理"),
    "impute": ("描述", "缺失处理：先诊断模式与机制提示，再决定完整病例/MICE/敏感性分析；单数据集插补不等于多重插补"),
    "missing_report": ("描述", "任何数据接入后必做：用于缺失机制判定（MCAR/MAR/MNAR）与数据契约确认"),
    "normality_test": ("描述", "参数/非参数方法选择的前置检验；n<3 或 n>5000 时结论需谨慎"),
    "levene_test": ("关联", "组间比较前置：判断方差齐性，决定 t/ANOVA 是否需要 Welch 校正"),
    "group_compare": ("关联", "两组独立/配对连续样本的均值差异；分组列至少 2 组且每组建议 n≥3"),
    "anova": ("关联", "三组及以上连续样本的组间差异；需分组列且各组建议 n≥3"),
    "chi_square": ("关联", "两个分类变量的独立性检验；期望频数不足时自动降级 Fisher（2×2）"),
    "correlation": ("关联", "两个及以上数值列的线性/单调关联强度；不构成因果结论"),
    "regression": ("预测", "连续结局的多因素关联与预测；自变量需数值化，样本量≥特征数×10 更稳"),
    "logistic_regression": ("预测", "二分类结局的风险因素分析（OR/AUC）；结局必须 0/1 且两类均有样本"),
    "timeseries_forecast": ("预测", "有序观测的短期趋势外推；需≥3 个有效点，仅适用无强季节性序列"),
    "aggregate_table": ("描述", "分组聚合汇总表（均值/中位数/计数等），作为交付表格或绘图数据源"),
}
_SLOT_META = {
    "describe": ("",),
    "descriptive_stats": ("value_col", "group_col"),
    "reference_range": ("value_col",),
    "one_sample_test": ("value_col",),
    "randomized_block_anova": ("group_col", "block_col", "value_col"),
    "mcnemar_test": ("row_col", "col_col"),
    "factorial_anova": ("factor_a", "factor_b", "value_col"),
    "repeated_measures_anova": ("subject_col", "within_col", "value_col"),
    "sample_size": ("",),
    "survival_analysis": ("time_col", "event_col", "group_col", "covariates"),
    "missing_report": ("",),
    "impute": ("value_col",),
    "normality_test": ("value_col",),
    "levene_test": ("group_col", "value_col"),
    "group_compare": ("group_col", "value_col"),
    "anova": ("group_col", "value_col"),
    "chi_square": ("row_col", "col_col"),
    "correlation": ("value_col",),
    "regression": ("target", "features"),
    "logistic_regression": ("target", "features"),
    "timeseries_forecast": ("value_col",),
    "aggregate_table": ("group_col", "value_col", "agg"),
}
for _name, (_task, _applic) in _TASK_META.items():
    _spec = _REGISTRY.get(_name)
    if _spec is not None:
        _REGISTRY[_name] = ToolSpec(
            name=_spec.name, title=_spec.title, category=_spec.category,
            description=_spec.description, params_model=_spec.params_model, charts=_spec.charts,
            handler=_spec.handler, min_rows=_spec.min_rows, group_param=_spec.group_param,
            accepts=_spec.accepts,
            task=_task, applicability=_applic,
            slots=tuple(s for s in _SLOT_META.get(_name, ()) if s),
            target_param=_spec.target_param,
        )

# 新增工具：方差齐性检验
_REGISTRY["levene_test"] = ToolSpec(
    name="levene_test",
    title="方差齐性检验",
    category=_CATEGORY_DESCRIBE,
    description="Levene 检验判断各组方差是否齐，决定组间比较是否需要 Welch 校正",
    params_model=PARAM_MODELS["levene_test"],
    charts=("boxplot",),
    handler=methods.levene_test,
    group_param="group_column",
    task="描述",
    applicability="组间比较的前置检验：连续值变量 + 分组列；与正态性检验配合决定最终检验方法",
    slots=("group_col", "value_col"),
)
_REGISTRY["aggregate_table"] = ToolSpec(
    name="aggregate_table",
    title="分组聚合表",
    category=_CATEGORY_DESCRIBE,
    description="按分组列对值变量做 mean/median/count/sum 等聚合，输出汇总表格（可交付导出）",
    params_model=PARAM_MODELS["aggregate_table"],
    charts=("grouped_bar", "pie", "bar"),
    handler=methods.aggregate_table,
    group_param="group_column",
    task="描述",
    applicability="需要汇总报表或为柱状/饼图准备聚合数据时使用；值变量应为数值列",
    slots=("group_col", "value_col", "agg"),
)

# 兼容别名：历史计划中的 hypothesis_test 等价于 group_compare
ALIASES = {"hypothesis_test": "group_compare"}

# 计划级硬错误码（阻断执行）；ORDINAL_HINT 为软提示
HARD_ISSUE_CODES = {
    "TOOL_NOT_FOUND", "COLUMN_NOT_FOUND", "MISSING_PARAM",
    "INVALID_PARAM", "INSUFFICIENT_DATA", "COLUMN_TYPE_MISMATCH",
}

# 产出 _next_frame 的工具（037 链间管道）。重跑与补图必须先重放这些节点，
# 否则下游会静默用回原始表。outlier_report 只出报告，不在此列。
FRAME_METHODS = frozenset({
    "impute",
    "dedupe",
    "filter_rows",
    "standardize",
    "bin_column",
    "winsorize",
})


def get_tool(name: str) -> ToolSpec | None:
    return _REGISTRY.get(ALIASES.get(name, name))


def all_tools() -> Iterable[ToolSpec]:
    return _REGISTRY.values()


def tool_catalog() -> list[dict]:
    """序列化目录：用于模型 info 注入与 GET /capabilities。"""
    return [
        {
            "name": spec.name,
            "title": spec.title,
            "category": spec.category,
            "description": spec.description,
            "task": spec.task,
            "applicability": spec.applicability,
            "accepts": list(spec.accepts),
            "slots": list(spec.slots),
            # 分组参数名（装配器据此提供「设为分组列」入口与前置提示）
            "group_param": spec.group_param,
            # 目标列由参数承载时（params.target / params.time_col），前端提示勾选位置
            "target_param": spec.target_param,
            "params": catalog_params(spec.params_model),
            "charts": list(spec.charts),
        }
        for spec in _REGISTRY.values()
    ]


def _choice_str(value: Any) -> str:
    """choice 参数的字符串归一化：布尔旧值映射为 yes/no（如 chi_square.correction）。"""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def _param_model_issues(
    spec: ToolSpec, params: dict, columns: list[str], title: str, index: int | None
) -> tuple[list[ToolIssue], dict | None]:
    """用该方法的 Pydantic 模型校验参数形状，再核对列名是否在表里。

    返回（问题列表, 归一化后的参数）。模型未通过时第二项为 None。
    """
    try:
        parsed = spec.params_model.model_validate(params)
    except ValidationError as exc:
        issues: list[ToolIssue] = []
        for err in exc.errors():
            loc = err.get("loc") or ()
            name = str(loc[0]) if loc else "params"
            kind = str(err.get("type") or "")
            message = str(err.get("msg") or "").removeprefix("Value error, ")
            field = spec.param(name) or {}
            hint = str(field.get("description") or message)
            if kind in ("missing", "too_short") or "必须" in message:
                code = ErrorCode.MISSING_PARAM
                if kind == "missing":
                    message = f"步骤「{title}」缺少必填参数 {name}"
            else:
                code = ErrorCode.INVALID_PARAM
            issues.append(
                ToolIssue(code=code.value, message=message, hint=hint, step_index=index)
            )
        return issues, None

    dumped = _with_host_keys(params, parsed)
    issues = []
    listed = ", ".join(columns[:12])
    for item in catalog_params(spec.params_model):
        value = dumped.get(item["name"])
        if item["type"] == "column" and value and value not in columns:
            issues.append(
                ToolIssue(
                    code=ErrorCode.COLUMN_NOT_FOUND.value,
                    message=f"参数 {item['name']} 引用了不存在的列：{value}",
                    hint=f"数据现有列：{listed}",
                    step_index=index,
                )
            )
        elif item["type"] == "column_list" and isinstance(value, list):
            unknown = [str(column) for column in value if column not in columns]
            if unknown:
                issues.append(
                    ToolIssue(
                        code=ErrorCode.COLUMN_NOT_FOUND.value,
                        message=f"参数 {item['name']} 含不存在的列：{', '.join(unknown)}",
                        hint=f"数据现有列：{listed}",
                        step_index=index,
                    )
                )
        elif item["type"] == "conditions" and isinstance(value, list):
            for condition in value:
                column_name = condition.get("column") if isinstance(condition, dict) else None
                if column_name and column_name not in columns:
                    issues.append(
                        ToolIssue(
                            code=ErrorCode.COLUMN_NOT_FOUND.value,
                            message=f"筛选条件引用了不存在的列：{column_name}",
                            hint=f"数据现有列：{listed}",
                            step_index=index,
                        )
                    )
    extras = {key: value for key, value in params.items() if str(key).startswith("_")}
    return issues, {**dumped, **extras}


def _column_names(df_or_columns: Any) -> list[str]:
    from medsta.data.profiler import TableProfile

    if isinstance(df_or_columns, pd.DataFrame):
        return list(df_or_columns.columns)
    if isinstance(df_or_columns, TableProfile):
        return list(df_or_columns.columns.keys())
    return list(df_or_columns)


@dataclass
class _ValidationInput:
    """仅在一次校验中共享列信息，避免重复扫描和耗尽一次性迭代器。"""

    source: pd.DataFrame | Iterable[str]

    @cached_property
    def columns(self) -> list[str]:
        return _column_names(self.source)

    @cached_property
    def types(self) -> dict[str, str]:
        return _resolve_types(self.source)


def validate_step(
    step: Any, df_or_columns: pd.DataFrame | Iterable[str], index: int | None = None
) -> list[ToolIssue]:
    """校验一步计划：工具存在、列存在、必填参数、取值合法、数据充分。"""
    return _validate_step(step, _ValidationInput(df_or_columns), index)


def _validate_step(step: Any, data: _ValidationInput, index: int | None) -> list[ToolIssue]:
    issues: list[ToolIssue] = []

    def add(code: ErrorCode, message: str, hint: str = "") -> None:
        issues.append(ToolIssue(code=code.value, message=message, hint=hint, step_index=index))

    spec = get_tool(step.method)
    if spec is None:
        add(
            ErrorCode.TOOL_NOT_FOUND,
            f"未知统计方法：{step.method}",
            f"可用方法：{', '.join(sorted(_REGISTRY))}",
        )
        return issues

    rationale = getattr(step, "rationale", "")
    if not str(rationale).strip():
        add(
            ErrorCode.MISSING_PARAM,
            f"步骤「{step.title}」缺少选择依据 rationale",
            "必须说明为何选择该方法：数据类型、任务性质、样本特征与方法适用性",
        )

    columns = data.columns
    column_types = data.types
    for column in step.target_columns:
        col_type = column_types.get(column)
        if col_type == "index":
            add(
                ErrorCode.COLUMN_TYPE_MISMATCH,
                f"列「{column}」为序列索引类型，默认不参与统计",
                "如确需分析请在画像中把类型改为连续型",
            )
        elif col_type == "ordinal" and spec.accepts and "continuous" in spec.accepts and "ordinal" not in spec.accepts:
            issues.append(ToolIssue(
                code="ORDINAL_HINT",
                message=(
                    f"列「{column}」是数值-等级型：参数检验前提不稳，"
                    "正态性不满足时策略链会降级非参数方法；"
                    "等级资料更稳妥的做法是显式指定非参数检验"
                ),
                hint="次优方案：Mann-Whitney / Kruskal-Wallis；或改用卡方与频数描述",
                step_index=index,
            ))
        elif (
            spec.accepts
            and col_type in ("categorical", "ordinal", "continuous")
            and col_type not in spec.accepts
        ):
            if col_type == "categorical" and spec.group_param:
                # 类别列被放进 target_columns 是最常见的误用：它们通常是分组因子
                # （「是否手术」分组比较指标），而非待分析的值变量
                suggestion = (
                    f"「{column}」更像分组变量：target_columns 只放数值列，"
                    f"并在 params.{spec.group_param} 里选它（至少 2 组）；"
                    "若本意是比较组间率/构成，请改用 chi_square"
                )
            else:
                suggestion = {
                    "categorical": "类别型可用 chi_square 或频数描述",
                    "ordinal": "等级型建议非参数方法（Mann-Whitney / Kruskal-Wallis）",
                    "continuous": "连续型建议分箱后用卡方，或改用连续型方法",
                }.get(col_type, "")
            add(
                ErrorCode.COLUMN_TYPE_MISMATCH,
                f"列「{column}」是{col_type}型，不适用于 {spec.name}",
                suggestion,
            )
    for column in step.target_columns:
        if column not in columns:
            add(
                ErrorCode.COLUMN_NOT_FOUND,
                f"步骤「{step.title}」引用了不存在的列：{column}",
                f"数据现有列：{', '.join(columns[:12])}",
            )
    # chi_square/mcnemar 允许 params-only：row_column/col_column 完整指定时
    # 与后段「两列来源：target_columns 或 params」特例自洽（批次11：消除先拦矛盾）
    early_params = (
        dict(step.params or {}) if spec.name in ("chi_square", "mcnemar_test") else {}
    )
    params_only = bool(early_params.get("row_column")) and bool(early_params.get("col_column"))
    # 目标列也可以由参数承载（regression/logistic 的 params.target、生存的 params.time_col）：
    # 这些工具的计算入口只读 params，强制 target_columns 会让「参数已填全」的方案被判非法
    params_target = bool(spec.target_param and (step.params or {}).get(spec.target_param))
    if (
        not step.target_columns
        and not params_only
        and not params_target
        and spec.name not in _NO_TARGET_TOOLS
    ):
        hint = (
            f"该方法的分析目标在参数里选：params.{spec.target_param}"
            if spec.target_param
            else "勾选目标列，或检查该方法必填参数"
        )
        add(ErrorCode.INVALID_PARAM, f"步骤「{step.title}」至少需要一个目标列", hint)

    if step.chart_type != "none" and step.chart_type not in spec.charts:
        add(
            ErrorCode.INVALID_PARAM,
            f"方法 {spec.name} 不支持图表 {step.chart_type}",
            f"可用图表：{', '.join(spec.charts) or 'none'}",
        )

    raw_params = dict(step.params or {})
    param_issues, normalized = _param_model_issues(
        spec, raw_params, columns, str(step.title), index
    )
    issues.extend(param_issues)
    params = normalized if normalized is not None else raw_params

    hard_issues = [issue for issue in issues if issue.code in HARD_ISSUE_CODES]
    if hard_issues:
        return hard_issues  # 软提示（ORDINAL_HINT 等）继续走数据充分性检查

    # chi_square 的两列来源：target_columns 或 params
    if spec.name == "chi_square" and len(step.target_columns) < 2:
        for name in ("row_column", "col_column"):
            if params.get(name) is None:
                add(
                    ErrorCode.MISSING_PARAM,
                    f"步骤「{step.title}」缺少必填参数 {name}",
                    "chi_square 需两个分类列：可用 target_columns 给 2 列，或填 row_column/col_column",
                )

    hard_issues = [issue for issue in issues if issue.code in HARD_ISSUE_CODES]
    if hard_issues:
        return hard_issues

    if isinstance(data.source, pd.DataFrame):
        issues.extend(_check_data(spec, step, data.source, params, index))
    return issues


def _check_data(
    spec: ToolSpec, step: Any, df: pd.DataFrame, params: dict, index: int | None
) -> list[ToolIssue]:
    issues: list[ToolIssue] = []

    def add(code: ErrorCode, message: str, hint: str = "") -> None:
        issues.append(ToolIssue(code=code.value, message=message, hint=hint, step_index=index))

    if spec.name in ("missing_report", "describe", "aggregate_table", "mcnemar_test"):
        # 这些方法原生支持分类列，不做数值量检查
        return issues

    if spec.group_param:
        group_column = params.get(spec.group_param)
        if group_column:
            group_count = df[group_column].nunique(dropna=True)
            if group_count < 2:
                add(
                    ErrorCode.INSUFFICIENT_DATA,
                    f"分组列「{group_column}」只有 {group_count} 组，至少需要 2 组",
                    "换一个分组列，或先上传含多组的数据",
                )
            elif spec.name == "anova" and _choice_str(params.get("correction") or "snk") == "dunnett":
                control = str(params.get("control_group") or "").strip()
                if control:
                    labels = [str(value) for value in pd.unique(df[group_column].dropna())]
                    if control not in labels:
                        add(
                            ErrorCode.INVALID_PARAM,
                            f"对照组「{control}」不在分组列「{group_column}」中",
                            f"可选组：{', '.join(labels[:12])}",
                        )
            elif spec.name == "group_compare" and group_count > 2:
                # group_compare 只比较前两组；静默丢弃第三组会造成错误结论
                add(
                    ErrorCode.INVALID_PARAM,
                    f"分组列「{group_column}」有 {group_count} 组，两组比较只覆盖前两组",
                    "多组比较请改用 anova；或先筛选/合并为两组再比较",
                )
            for column in step.target_columns:
                valid = pd.to_numeric(df[column], errors="coerce").dropna()
                if len(valid) < spec.min_rows:
                    add(
                        ErrorCode.INSUFFICIENT_DATA,
                        f"列「{column}」有效数值仅 {len(valid)} 个，至少需要 {spec.min_rows} 个",
                    )
            return issues

    if spec.name == "chi_square":
        if len(step.target_columns) >= 2:
            first, second = step.target_columns[0], step.target_columns[1]
        else:
            first, second = params["row_column"], params["col_column"]
        if df[first].nunique() < 2 or df[second].nunique() < 2:
            add(ErrorCode.INSUFFICIENT_DATA, "列联表需每个变量至少 2 个类别")
        return issues

    for column in step.target_columns:
        valid = pd.to_numeric(df[column], errors="coerce").dropna()
        if len(valid) < spec.min_rows:
            add(
                ErrorCode.INSUFFICIENT_DATA,
                f"列「{column}」有效数值仅 {len(valid)} 个，至少需要 {spec.min_rows} 个",
            )
    if spec.name == "logistic_regression":
        target = params.get("target")
        if target and target in df.columns:
            values = set(pd.to_numeric(df[target], errors="coerce").dropna().unique())
            if not values <= {0.0, 1.0}:
                add(
                    ErrorCode.INVALID_PARAM,
                    f"logistic 回归结局「{target}」必须为 0/1 二分类",
                    "请先对结局做二值化，或改用线性回归",
                )
    return issues


def validate_plan(plan: Any, df_or_columns: pd.DataFrame | Iterable[str]) -> list[ToolIssue]:
    issues: list[ToolIssue] = []
    data = _ValidationInput(df_or_columns)
    for index, step in enumerate(plan.steps):
        issues.extend(_validate_step(step, data, index))
    return issues


def _with_host_keys(raw: dict, parsed: Any) -> dict:
    """模型字段以外的键原样保留。

    出图确认写入的 alpha、多重比较 correction，以及 `_` 开头的图表元素，
    都不属于方法参数模型，不能在归一化时丢掉。
    """
    dumped = parsed.model_dump(exclude_none=True)
    known = set(type(parsed).model_fields)
    for key, value in raw.items():
        if key not in known:
            dumped[key] = value
    return dumped


def normalize_params(spec: ToolSpec, step: Any) -> dict:
    """按该方法的参数模型填默认值并归一可选值；宿主写入的额外键原样保留。"""
    raw = dict(step.params or {})
    try:
        parsed = spec.params_model.model_validate(raw)
    except ValidationError:
        return raw
    return _with_host_keys(raw, parsed)


def execute_step(
    df: pd.DataFrame, step: Any, artifact_dir: Any, index: int
) -> tuple[dict, str | None]:
    """执行一步并渲染图表；调用方应先用 validate_step 校验。

    出口契约：result 必须严格 JSON（tests/test_json_contract.py 硬门），
    管道内部键 `_next_frame` 在此剥离（037）。
    """
    result, artifact = _execute_step_impl(df, step, artifact_dir, index)
    result.pop("_next_frame", None)
    return result, artifact


def execute_step_with_frame(
    df: pd.DataFrame, step: Any, artifact_dir: Any, index: int
) -> tuple[dict, str | None, Any]:
    """executor 专用（037 链间管道）：额外返回数据产出型工具的 DataFrame。"""
    result, artifact = _execute_step_impl(df, step, artifact_dir, index)
    frame = result.pop("_next_frame", None)
    return result, artifact, frame


def _execute_step_impl(
    df: pd.DataFrame, step: Any, artifact_dir: Any, index: int
) -> tuple[dict, str | None]:
    import pathlib

    spec = get_tool(step.method)
    if spec is None:
        raise ValueError(f"未知统计方法：{step.method}")
    params = normalize_params(spec, step)
    # 内部保留键：需要落盘产物的 handler（如 impute）据此写文件，模型不可填写
    params["_artifact_dir"] = str(pathlib.Path(artifact_dir))
    params["_step_index"] = index
    result = spec.handler(df, step, params)
    # 单一入口兜底：新增方法只要登记 METHOD_NOTES 就自动带教材口径说明
    result.setdefault("method_note", METHOD_NOTES.get(spec.name, ""))
    artifact: str | None = None
    if step.chart_type != "none":
        # 渲染失败不连带丢弃统计结果：记录 chart_error，步骤仍算成功（E1）
        try:
            path = render_chart(df, step, pathlib.Path(artifact_dir), index, result=result)
            result["artifact"] = path.name
            artifact = path.name
        except Exception as exc:
            result["chart_error"] = f"图表渲染失败：{type(exc).__name__}: {str(exc)[:200]}"
    return result, artifact


def _resolve_types(df_or_profile: Any) -> dict[str, str]:
    """解析列类型：DataFrame 现场推断；TableProfile 直接取用户敲定值。"""
    from medsta.data.profiler import TableProfile, _infer_column_type

    if isinstance(df_or_profile, TableProfile):
        return {name: col.type for name, col in df_or_profile.columns.items()}
    if isinstance(df_or_profile, pd.DataFrame):
        types: dict[str, str] = {}
        for position, (name, series) in enumerate(df_or_profile.items()):
            inferred = _infer_column_type(series, str(name), position)
            # 未敲定画像时，index 只是推断建议，不据此拒绝统计
            types[str(name)] = "continuous" if inferred == "index" else inferred
        return types
    return {}
