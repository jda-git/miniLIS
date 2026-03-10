"""
miniLIS — Sample routes (the core of the system).
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Sample, Patient, ClinicalRequest, PanelStudy, AuditLog
from app.schemas.schemas import (
    FullSampleCreate, SampleOut, SampleDetail, SampleUpdate,
    SampleStatusUpdate, PanelStudyCreate, PanelStudyOut, PanelStudyStatusUpdate,
    PatientOut, RequestOut,
)
from app.api.deps import get_current_user
from app.models.user import User
from app.utils.enums import SampleStatus, PanelOrigin, PanelStatus, NotificationStatus
from app.models.notification import Notification

router = APIRouter(prefix="/samples", tags=["Samples"])


# ── Helper: get-or-create patient ──────────────────────────────

def _get_or_create_patient(db: Session, data) -> Patient:
    patient = db.query(Patient).filter(Patient.nhc_nasi == data.nhc_nasi).first()
    if patient:
        patient.first_name = data.first_name
        patient.last_name = data.last_name
        patient.full_name = f"{data.last_name}, {data.first_name}"
        if data.birth_date:
            patient.birth_date = data.birth_date
        if data.sex:
            patient.sex = data.sex
        return patient
    patient = Patient(
        first_name=data.first_name,
        last_name=data.last_name,
        full_name=f"{data.last_name}, {data.first_name}",
        nhc_nasi=data.nhc_nasi,
        birth_date=data.birth_date,
        sex=data.sex,
    )
    db.add(patient)
    db.flush()
    return patient


# ── POST /samples — full composite creation ───────────────────

@router.post("", response_model=SampleOut, status_code=status.HTTP_201_CREATED)
def create_sample(
    payload: FullSampleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Patient
    patient = _get_or_create_patient(db, payload.patient)

    # 2. Clinical Request
    req = ClinicalRequest(
        internal_request_number=payload.request.internal_request_number,
        request_date=payload.request.request_date,
        requesting_service=payload.request.requesting_service,
        requesting_physician=payload.request.requesting_physician,
        clinical_suspicion=payload.request.clinical_suspicion,
        priority=payload.request.priority,
        patient_id=patient.id,
    )
    db.add(req)
    db.flush()

    # 3. Sample
    sample = Sample(
        internal_sample_number=payload.sample.internal_sample_number,
        reception_datetime=payload.sample.reception_datetime,
        sample_type=payload.sample.sample_type,
        source_service=payload.sample.source_service,
        observations=payload.sample.observations,
        status=SampleStatus.RECIBIDA,
        patient_id=patient.id,
        request_id=req.id,
        created_by_user_id=current_user.id,
    )
    db.add(sample)
    db.flush()

    # 4. Initial panels
    for p in payload.initial_panels:
        panel = PanelStudy(
            sample_id=sample.id,
            panel_code=p.panel_code,
            panel_name=p.panel_name,
            origin_type=PanelOrigin.INITIAL_REQUEST,
            requested_by_user_id=current_user.id,
        )
        db.add(panel)

    # 5. Audit
    db.add(AuditLog(
        entity_name="Sample", entity_id=str(sample.id),
        action="CREATED", user_id=current_user.id,
        source_client="registro_muestras",
    ))

    db.commit()
    db.refresh(sample)
    return sample


# ── GET /samples — list with filters ──────────────────────────

@router.get("", response_model=list[SampleDetail])
def list_samples(
    status: Optional[SampleStatus] = None,
    sample_type: Optional[str] = None,
    patient_name: Optional[str] = None,
    nhc_nasi: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = Query(200, le=1000),
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(Sample)
    if status:
        q = q.filter(Sample.status == status)
    if sample_type:
        q = q.filter(Sample.sample_type.ilike(f"%{sample_type}%"))
    if nhc_nasi:
        q = q.join(Patient).filter(Patient.nhc_nasi.ilike(f"%{nhc_nasi}%"))
    if patient_name:
        q = q.join(Patient).filter(Patient.full_name.ilike(f"%{patient_name}%"))
    if date_from:
        q = q.filter(Sample.reception_datetime >= date_from)
    if date_to:
        q = q.filter(Sample.reception_datetime <= date_to + "T23:59:59")

    q = q.order_by(Sample.reception_datetime.desc())
    return q.offset(offset).limit(limit).all()


# ── GET /samples/pending — for informes ───────────────────────

@router.get("/pending", response_model=list[SampleDetail])
def list_pending(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return (
        db.query(Sample)
        .filter(Sample.status.in_([
            SampleStatus.RECIBIDA,
            SampleStatus.PENDIENTE_PROCESADO,
            SampleStatus.EN_ESTUDIO,
            SampleStatus.PENDIENTE_INFORME,
        ]))
        .order_by(Sample.reception_datetime.desc())
        .all()
    )


# ── GET /samples/pending-panels ───────────────────────────────

@router.get("/pending-panels", response_model=list[PanelStudyOut])
def list_pending_panels(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return (
        db.query(PanelStudy)
        .filter(PanelStudy.status == PanelStatus.PENDIENTE)
        .filter(PanelStudy.origin_type == PanelOrigin.ADDED_FROM_REPORT)
        .order_by(PanelStudy.created_at.desc())
        .all()
    )


# ── GET /samples/{id} ────────────────────────────────────────

@router.get("/{sample_id}", response_model=SampleDetail)
def get_sample(sample_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sample = db.query(Sample).get(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Muestra no encontrada")
    return sample


# ── PATCH /samples/{id} ──────────────────────────────────────

@router.patch("/{sample_id}", response_model=SampleOut)
def update_sample(
    sample_id: int,
    data: SampleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sample = db.query(Sample).get(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Muestra no encontrada")

    # Optimistic concurrency check
    if data.version != sample.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La muestra ha sido modificada por otro usuario. Recargue antes de guardar.",
        )

    changes = []
    for field in ["sample_type", "source_service", "observations"]:
        new_val = getattr(data, field)
        if new_val is not None:
            old_val = getattr(sample, field)
            if str(old_val) != str(new_val):
                changes.append((field, str(old_val), str(new_val)))
            setattr(sample, field, new_val)

    sample.version += 1
    for field, old, new in changes:
        db.add(AuditLog(
            entity_name="Sample", entity_id=str(sample.id),
            action="UPDATED", field_name=field,
            old_value=old, new_value=new,
            user_id=current_user.id,
        ))

    db.commit()
    db.refresh(sample)
    return sample


# ── PATCH /samples/{id}/status ────────────────────────────────

@router.patch("/{sample_id}/status", response_model=SampleOut)
def update_sample_status(
    sample_id: int,
    data: SampleStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sample = db.query(Sample).get(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Muestra no encontrada")
    if data.version != sample.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Conflicto de versión")

    old_status = sample.status
    sample.status = data.status
    sample.version += 1

    if data.status in [SampleStatus.INFORMADA, SampleStatus.INFORMADA_CON_INCIDENCIA]:
        sample.reported = True

    db.add(AuditLog(
        entity_name="Sample", entity_id=str(sample.id),
        action="STATUS_CHANGE", field_name="status",
        old_value=old_status, new_value=data.status,
        user_id=current_user.id,
    ))
    db.commit()
    db.refresh(sample)
    return sample


# ── POST /samples/{id}/panels — add panel ─────────────────────

@router.post("/{sample_id}/panels", response_model=PanelStudyOut, status_code=status.HTTP_201_CREATED)
def add_panel(
    sample_id: int,
    data: PanelStudyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sample = db.query(Sample).get(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Muestra no encontrada")

    panel = PanelStudy(
        sample_id=sample_id,
        panel_code=data.panel_code,
        panel_name=data.panel_name,
        origin_type=data.origin_type,
        requested_by_user_id=current_user.id,
    )
    db.add(panel)
    db.flush()

    # If added from report, generate notification for reception
    if data.origin_type == PanelOrigin.ADDED_FROM_REPORT:
        notif = Notification(
            notification_type="PANEL_ADDED",
            sample_id=sample_id,
            panel_study_id=panel.id,
            message=f"Panel '{data.panel_name}' añadido a muestra {sample.internal_sample_number}",
            target_role="RECEPCION",
            status=NotificationStatus.CREADA,
        )
        db.add(notif)

    db.add(AuditLog(
        entity_name="PanelStudy", entity_id=str(panel.id),
        action="CREATED", user_id=current_user.id,
        new_value=f"{data.panel_code} ({data.origin_type})",
    ))

    db.commit()
    db.refresh(panel)
    return panel


# ── GET /samples/{id}/panels ──────────────────────────────────

@router.get("/{sample_id}/panels", response_model=list[PanelStudyOut])
def get_panels(sample_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(PanelStudy).filter(PanelStudy.sample_id == sample_id).all()


# ── PATCH /panels/{id}/status ─────────────────────────────────

@router.patch("/panels/{panel_id}/status", response_model=PanelStudyOut)
def update_panel_status(
    panel_id: int,
    data: PanelStudyStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    panel = db.query(PanelStudy).get(panel_id)
    if not panel:
        raise HTTPException(status_code=404, detail="Panel no encontrado")
    if data.version != panel.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Conflicto de versión")

    old_status = panel.status
    panel.status = data.status
    panel.version += 1

    db.add(AuditLog(
        entity_name="PanelStudy", entity_id=str(panel.id),
        action="STATUS_CHANGE", field_name="status",
        old_value=old_status, new_value=data.status,
        user_id=current_user.id,
    ))
    db.commit()
    db.refresh(panel)
    return panel
