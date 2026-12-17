"""分析报告导出路由（040）：风格（academic/lite）× 格式（docx/pdf/md）。"""
from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from medsta.reporting import build_report_document, render_docx, render_markdown, render_pdf

router = APIRouter()

_STYLES = ("academic", "lite")
_FORMATS = ("docx", "pdf", "md")


@router.get("/report/{session_id}")
def export_report(
    session_id: str,
    request: Request,
    style: str = "academic",
    format: str = "docx",
    report_id: str | None = None,
) -> Response:
    service = request.app.state.service
    if style not in _STYLES:
        raise HTTPException(status_code=400, detail=f"未知风格：{style}（可选 {'/'.join(_STYLES)}）")
    if format not in _FORMATS:
        raise HTTPException(status_code=400, detail=f"未知格式：{format}（可选 {'/'.join(_FORMATS)}）")

    if report_id:
        report = service.report_history.get(session_id, {}).get(report_id)
    else:
        report = service.reports.get(session_id)
    if not report:
        detail = "历史报告不可用，请确认编号或在原表重新分析" if report_id else "该会话暂无可导出的分析报告"
        raise HTTPException(status_code=404, detail=detail)

    data, plan = service.report_source(session_id, report)
    if data is None:
        raise HTTPException(status_code=404, detail="缺少报告来源，请使用原工作表重新分析")
    label = data.name or session_id

    document = build_report_document(
        session_label=label,
        plan=plan,
        report=report,
        style=style,
        artifact_dir=data.artifact_dir,
    )
    safe_name = quote(f"分析报告-{label[:20]}")

    if format == "md":
        return Response(
            content=render_markdown(document),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_name}.md"},
        )
    if format == "docx":
        return Response(
            content=render_docx(document),
            media_type=(
                "application/vnd.openxmlformats-officedocument"
                ".wordprocessingml.document"
            ),
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{safe_name}.docx"
            },
        )
    try:
        payload = render_pdf(document)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from None
    return Response(
        content=payload,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{safe_name}.pdf"},
    )
