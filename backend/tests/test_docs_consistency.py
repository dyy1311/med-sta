"""公开发布文档与代码的一致性约束。

检查版本、发布说明与相对链接的一致性。
产品说明覆盖全部工具名，README 不写会过期的计数，相对链接指向真实文件。
"""
from __future__ import annotations

import json
import pathlib
import re

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
README = REPO_ROOT / "README.md"
README_EN = REPO_ROOT / "README.en.md"
GUIDES = REPO_ROOT / "docs/guide"
GUIDE = GUIDES / "02-user-guide.md"
GUIDE_EN = GUIDES / "02-user-guide.en.md"
PUBLISHED = (
    README, README_EN, REPO_ROOT / "CHANGELOG.md", REPO_ROOT / "CHANGELOG.en.md",
    REPO_ROOT / "CONTRIBUTING.md", REPO_ROOT / "CONTRIBUTING.en.md", REPO_ROOT / "LICENSE.zh.md",
    *(REPO_ROOT / "frontend").glob("*.md"),
    *GUIDES.glob("*.md"),
)

_VOLATILE_COUNT = re.compile(r"\d+\s*(项\b|passed|类统计方法)")


def _read(path: pathlib.Path) -> str:
    assert path.exists(), f"文档尚未创建：{path.relative_to(REPO_ROOT)}"
    return path.read_text(encoding="utf-8")


def _registered_tools() -> set[str]:
    from medsta.stats import registry

    return {spec.name for spec in registry.all_tools()}


def test_readme_has_no_volatile_counts() -> None:
    """README 不写具体测试计数或方法类数，避免再次过期。"""
    for path in (README, README_EN):
        offenders = _VOLATILE_COUNT.findall(_read(path))
        assert offenders == [], f"{path.name} 出现易过期计数：{offenders}"


def test_published_docs_have_no_personal_setup_or_agent_instructions() -> None:
    pattern = re.compile(
        r"维护者.{0,6}(电脑|本机)|maintainer['’]s (machine|computer)|"
        r"superpowers:[\w-]+|(?:mamba|conda) environment\s*`\w+`|在名为\s*`\w+`\s*的 mamba|"
        r"/(?:home|Users)/[\w.-]+/",
        re.IGNORECASE,
    )
    offenders = [str(p.relative_to(REPO_ROOT)) for p in PUBLISHED if pattern.search(_read(p))]
    assert offenders == []


def test_doc_links_resolve() -> None:
    """公开发布文档中的相对链接必须指向真实文件。"""
    broken: list[str] = []
    for path in PUBLISHED:
        text = _read(path)
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "mailto:")):
                continue
            relative, _, fragment = target.partition("#")
            candidate = (path.parent / relative).resolve() if relative else path
            if candidate.is_file() and candidate.is_relative_to(REPO_ROOT):
                if not fragment:
                    continue
                headings = re.findall(r"^#+ (.+)$", _read(candidate), re.MULTILINE)
                slugs = {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in headings}
                if fragment in slugs:
                    continue
            broken.append(f"{path.relative_to(REPO_ROOT)} -> {target}")

    assert broken == []


@pytest.mark.parametrize("path", [GUIDE, GUIDE_EN])
def test_product_guide_covers_all_tools(path: pathlib.Path) -> None:
    """产品说明的能力名单必须覆盖全部工具。"""
    text = _read(path)
    missing = [name for name in sorted(_registered_tools()) if f"`{name}`" not in text]

    assert missing == [], f"{path.name} 未覆盖：{missing}"


@pytest.mark.parametrize("phrase", ["12 类统计方法", "后端 200 项", "前端 35 项"])
def test_no_deprecated_phrasing(phrase: str) -> None:
    """已过期的表述不得出现在公开发布文档里。"""
    for path in (README, README_EN, GUIDE, GUIDE_EN):
        assert phrase not in _read(path), f"{path.name} 仍含过期表述「{phrase}」"


def test_release_versions_match(app) -> None:
    try:
        import tomllib
    except ModuleNotFoundError:  # Python 3.10 下由 pytest 安装
        import tomli as tomllib

    version = tomllib.loads(_read(REPO_ROOT / "backend/pyproject.toml"))["project"]["version"]
    package = json.loads(_read(REPO_ROOT / "frontend/package.json"))
    lock = json.loads(_read(REPO_ROOT / "frontend/package-lock.json"))
    assert app.openapi()["info"]["version"] == version
    assert package["version"] == lock["version"] == lock["packages"][""]["version"] == version
    for changes in ("CHANGELOG.md", "CHANGELOG.en.md"):
        assert re.search(rf"^## {re.escape(version)}(?:\s|$)", _read(REPO_ROOT / changes), re.MULTILINE)


def test_bilingual_public_documents_and_diagrams():
    from xml.etree import ElementTree

    for path in PUBLISHED:
        if path.name == "LICENSE.zh.md":
            assert "(LICENSE)" in _read(path)
            continue
        if path.name.endswith(".en.md"):
            assert path.with_name(path.name.replace(".en.md", ".md")).is_file()
            continue
        english = path.with_suffix(".en.md")
        assert english.is_file(), path
        assert english.name in _read(path)
        assert path.name in _read(english)
    for name in ("01-workflow", "02-architecture"):
        for lang in ("", ".en"):
            path = REPO_ROOT / f"docs/guide/figures/{name}{lang}.svg"
            svg = ElementTree.parse(path).getroot()
            assert svg.findtext("{*}title") and svg.findtext("{*}desc")
            assert len(svg.findall(".//{*}text")) >= 10
            assert path.name in _read(REPO_ROOT / f"README{lang}.md")
