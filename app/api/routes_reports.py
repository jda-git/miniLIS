"""
miniLIS — Report routes.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Sample, Report, AuditLog, Incident
from app.schemas.schemas import ReportCreate, ReportUpdate, ReportFinalize, ReportOut
from app.api.deps import get_current_user
from app.models.user import User
from app.utils.enums import ReportStatus, SampleStatus, NotificationStatus
from app.models.notification import Notification

router = APIRouter(tags=["Reports"])


@router.post("/samples/{sample_id}/report", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(
    sample_id: int,
    data: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sample = db.query(Sample).get(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Muestra no encontrada")
    if db.query(Report).filter(Report.sample_id == sample_id).first():
        raise HTTPException(status_code=400, detail="Ya existe un informe para esta muestra")

    report = Report(
        sample_id=sample_id,
        report_status=data.report_status,
        draft_data_json=data.draft_data_json,
        summary_text=data.summary_text,
        opened_by_user_id=current_user.id,
    )
    db.add(report)

    # Update sample status
    if sample.status in [SampleStatus.RECIBIDA, SampleStatus.PENDIENTE_PROCESADO, SampleStatus.PENDIENTE_INFORME]:
        sample.status = SampleStatus.EN_ESTUDIO
        sample.version += 1

    db.add(AuditLog(
        entity_name="Report", entity_id="new",
        action="CREATED", user_id=current_user.id,
    ))
    db.commit()
    db.refresh(report)
    return report


@router.get("/samples/{sample_id}/report", response_model=ReportOut)
def get_report(sample_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    report = db.query(Report).filter(Report.sample_id == sample_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Informe no encontrado")
    return report


@router.patch("/reports/{report_id}", response_model=ReportOut)
def update_report(
    report_id: int,
    data: ReportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(Report).get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Informe no encontrado")
    if data.version != report.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Conflicto de versión")

    for field in ["report_status", "draft_data_json", "summary_text", "docx_path", "pdf_path"]:
        val = getattr(data, field, None)
        if val is not None:
            setattr(report, field, val)

    report.version += 1
    db.add(AuditLog(
        entity_name="Report", entity_id=str(report.id),
        action="UPDATED", user_id=current_user.id,
    ))
    db.commit()
    db.refresh(report)
    return report


@router.post("/reports/{report_id}/finalize", response_model=ReportOut)
def finalize_report(
    report_id: int,
    data: ReportFinalize,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(Report).get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Informe no encontrado")

    report.report_status = ReportStatus.EMITIDO
    report.summary_text = data.summary_text
    report.docx_path = data.docx_path
    report.pdf_path = data.pdf_path
    report.validated_by_user_id = current_user.id
    report.validated_at = datetime.now(timezone.utc)
    report.version += 1

    # Update sample status
    sample = db.query(Sample).get(report.sample_id)
    if sample:
        has_open_incidents = db.query(Incident).filter(
            Incident.sample_id == sample.id,
            Incident.resolved == False,
        ).count() > 0

        if has_open_incidents:
            sample.status = SampleStatus.INFORMADA_CON_INCIDENCIA
        else:
            sample.status = SampleStatus.INFORMADA
        sample.reported = True
        sample.version += 1

        # Notification for reception
        db.add(Notification(
            notification_type="REPORT_FINALIZED",
            sample_id=sample.id,
            message=f"Informe finalizado para muestra {sample.internal_sample_number}",
            target_role="RECEPCION",
            status=NotificationStatus.CREADA,
        ))

    db.add(AuditLog(
        entity_name="Report", entity_id=str(report.id),
        action="FINALIZED", user_id=current_user.id,
    ))
    db.commit()
    db.refresh(report)
    return report
