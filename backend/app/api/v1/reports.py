import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.report import Report, ReportTemplate
from app.repositories.base import TenantScopedRepository
from app.schemas.report import ReportCreate, ReportOut, ReportTemplateOut
from app.services.report_service import generate_report_by_id

router = APIRouter(tags=["reports"])


class ReportRepo(TenantScopedRepository[Report]):
    model = Report


@router.get("/report-templates", response_model=list[ReportTemplateOut])
async def list_templates(ctx: RequestContext = Depends(require_permission("reports.read")), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(ReportTemplate).where(
                (ReportTemplate.organization_id == ctx.organization_id) | (ReportTemplate.organization_id.is_(None))
            )
        )
    ).scalars().all()
    return rows


@router.post("/reports", response_model=ReportOut, status_code=201)
async def create_report(
    payload: ReportCreate,
    ctx: RequestContext = Depends(require_permission("reports.write")),
    db: AsyncSession = Depends(get_db),
):
    try:
        report = await generate_report_by_id(db, ctx, payload.template_id, payload.parameters)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    await db.commit()
    return report


@router.get("/reports/{report_id}/export")
async def export_report(
    report_id: uuid.UUID,
    format: str = "csv",
    ctx: RequestContext = Depends(require_permission("reports.read")),
    db: AsyncSession = Depends(get_db),
):
    from fastapi.responses import Response

    report = await ReportRepo(db, ctx.organization_id).get(report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")

    if format == "csv":
        import csv
        import io

        buf = io.StringIO()
        writer = csv.writer(buf)
        data = report.parameters.get("data", {})
        writer.writerow(["field", "value"])
        for key, value in data.items():
            writer.writerow([key, value])
        return Response(content=buf.getvalue(), media_type="text/csv")

    if format == "pdf":
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except ImportError:
            raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "PDF export requires the 'reportlab' package")
        import io

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        y = 750
        c.drawString(50, y, f"AEGIS Report — source: {', '.join(report.source_refs)}")
        y -= 30
        for key, value in report.parameters.get("data", {}).items():
            c.drawString(50, y, f"{key}: {value}")
            y -= 20
        c.save()
        return Response(content=buf.getvalue(), media_type="application/pdf")

    raise HTTPException(status.HTTP_400_BAD_REQUEST, "format must be 'csv' or 'pdf'")
