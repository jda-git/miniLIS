"""
miniLIS — Notification routes.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.notification import Notification
from app.schemas.schemas import NotificationOut
from app.api.deps import get_current_user
from app.models.user import User
from app.utils.enums import NotificationStatus

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Notification).filter(
        (Notification.target_user_id == current_user.id) |
        (Notification.target_role == current_user.role) |
        (Notification.target_role == None)
    )
    return q.order_by(Notification.created_at.desc()).limit(limit).all()


@router.get("/unread", response_model=list[NotificationOut])
def list_unread(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(Notification).filter(
        Notification.status.in_([NotificationStatus.CREADA, NotificationStatus.MOSTRADA]),
        (Notification.target_user_id == current_user.id) |
        (Notification.target_role == current_user.role) |
        (Notification.target_role == None),
    )
    return q.order_by(Notification.created_at.desc()).all()


@router.post("/{notif_id}/displayed", response_model=NotificationOut)
def mark_displayed(notif_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    notif = db.query(Notification).get(notif_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notificación no encontrada")
    if notif.status == NotificationStatus.CREADA:
        notif.status = NotificationStatus.MOSTRADA
        notif.displayed_at = datetime.now(timezone.utc)
        db.commit()
    db.refresh(notif)
    return notif


@router.post("/{notif_id}/read", response_model=NotificationOut)
def mark_read(notif_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    notif = db.query(Notification).get(notif_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notificación no encontrada")
    if notif.status in [NotificationStatus.CREADA, NotificationStatus.MOSTRADA]:
        notif.status = NotificationStatus.LEIDA
        notif.read_at = datetime.now(timezone.utc)
        db.commit()
    db.refresh(notif)
    return notif


@router.post("/{notif_id}/ack", response_model=NotificationOut)
def acknowledge(notif_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notif = db.query(Notification).get(notif_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notificación no encontrada")
    notif.status = NotificationStatus.RECONOCIDA
    notif.acknowledged_at = datetime.now(timezone.utc)
    notif.acknowledged_by_user_id = current_user.id
    db.commit()
    db.refresh(notif)
    return notif
