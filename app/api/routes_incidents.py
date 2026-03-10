"""
miniLIS — Incident routes.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Sample, Incident, AuditLog
from app.models.notification import Notification
from app.schemas.schemas import IncidentCreate, IncidentUpdate, IncidentOut
from app.api.deps import get_current_user
from app.models.user import User
from app.utils.enums import NotificationStatus

router = APIRouter(tags=["Incidents"])


@router.post("/samples/{sample_id}/incidents", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    sample_id: int,
    data: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sample = db.query(Sample).get(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Muestra no encontrada")

    incident = Incident(
        sample_id=sample_id,
        incident_type=data.incident_type,
        description=data.description,
        severity=data.severity,
        created_by_user_id=current_user.id,
    )
    db.add(incident)
    sample.has_incident = True
    sample.version += 1

    db.add(Notification(
        notification_type="INCIDENT_CREATED",
        sample_id=sample_id,
        message=f"Incidencia '{data.incident_type}' en muestra {sample.internal_sample_number}",
        target_role="RECEPCION",
        status=NotificationStatus.CREADA,
    ))

    db.add(AuditLog(
        entity_name="Incident", entity_id="new",
        action="CREATED", user_id=current_user.id,
    ))
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/samples/{sample_id}/incidents", response_model=list[IncidentOut])
def get_incidents(sample_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Incident).filter(Incident.sample_id == sample_id).all()


@router.patch("/incidents/{incident_id}", response_model=IncidentOut)
def update_incident(
    incident_id: int,
    data: IncidentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(Incident).get(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
    if data.resolved is not None:
        incident.resolved = data.resolved
        if data.resolved:
            incident.resolved_at = datetime.now(timezone.utc)
    if data.resolution_comment is not None:
        incident.resolution_comment = data.resolution_comment

    db.add(AuditLog(
        entity_name="Incident", entity_id=str(incident.id),
        action="UPDATED", user_id=current_user.id,
    ))
    db.commit()
    db.refresh(incident)
    return incident
