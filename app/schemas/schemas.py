"""
miniLIS — Pydantic schemas for all API entities.
"""
from __future__ import annotations

from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.utils.enums import (
    UserRole, SampleStatus, PanelStatus, PanelOrigin,
    ReportStatus, NotificationStatus, IncidentSeverity, Priority,
)


# ── Auth ───────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── User ───────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str
    full_name: str = ""
    password: str
    role: UserRole = UserRole.RECEPCION


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: UserRole
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime


# ── Patient ────────────────────────────────────────────────────

class PatientCreate(BaseModel):
    first_name: str
    last_name: str
    nhc_nasi: str
    birth_date: Optional[date] = None
    sex: Optional[str] = None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str
    full_name: str
    nhc_nasi: str
    birth_date: Optional[date] = None
    sex: Optional[str] = None
    created_at: datetime


# ── Clinical Request ───────────────────────────────────────────

class RequestCreate(BaseModel):
    internal_request_number: str
    request_date: date
    requesting_service: str = ""
    requesting_physician: Optional[str] = None
    clinical_suspicion: str = ""
    priority: Priority = Priority.NORMAL


class RequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    internal_request_number: str
    request_date: date
    requesting_service: str
    requesting_physician: Optional[str] = None
    clinical_suspicion: str
    priority: Priority
    patient_id: int
    created_at: datetime


class RequestUpdate(BaseModel):
    requesting_service: Optional[str] = None
    requesting_physician: Optional[str] = None
    clinical_suspicion: Optional[str] = None
    priority: Optional[Priority] = None


# ── Sample ─────────────────────────────────────────────────────

class SampleCreate(BaseModel):
    internal_sample_number: str
    reception_datetime: datetime
    sample_type: str
    source_service: str = ""
    observations: Optional[str] = None


class SampleUpdate(BaseModel):
    sample_type: Optional[str] = None
    source_service: Optional[str] = None
    observations: Optional[str] = None
    version: int  # required for optimistic concurrency


class SampleStatusUpdate(BaseModel):
    status: SampleStatus
    version: int


class SampleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    internal_sample_number: str
    reception_datetime: datetime
    sample_type: str
    source_service: str
    observations: Optional[str] = None
    status: SampleStatus
    patient_id: int
    request_id: int
    has_incident: bool
    reported: bool
    version: int
    created_by_user_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class SampleDetail(SampleOut):
    """Extended sample response with nested patient, request, panels."""
    patient: PatientOut
    request: RequestOut
    panels: list[PanelStudyOut] = []


# ── Panel Study ────────────────────────────────────────────────

class PanelStudyCreate(BaseModel):
    panel_code: str
    panel_name: str
    origin_type: PanelOrigin = PanelOrigin.INITIAL_REQUEST


class PanelStudyStatusUpdate(BaseModel):
    status: PanelStatus
    version: int


class PanelStudyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sample_id: int
    panel_code: str
    panel_name: str
    origin_type: PanelOrigin
    status: PanelStatus
    requested_by_user_id: Optional[int] = None
    version: int
    created_at: datetime
    updated_at: datetime


# ── Report ─────────────────────────────────────────────────────

class ReportCreate(BaseModel):
    report_status: ReportStatus = ReportStatus.NO_INICIADO
    draft_data_json: Optional[dict] = None
    summary_text: Optional[str] = None


class ReportUpdate(BaseModel):
    report_status: Optional[ReportStatus] = None
    draft_data_json: Optional[dict] = None
    summary_text: Optional[str] = None
    docx_path: Optional[str] = None
    pdf_path: Optional[str] = None
    version: int


class ReportFinalize(BaseModel):
    summary_text: str
    docx_path: Optional[str] = None
    pdf_path: Optional[str] = None


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sample_id: int
    report_status: ReportStatus
    draft_data_json: Optional[dict] = None
    summary_text: Optional[str] = None
    docx_path: Optional[str] = None
    pdf_path: Optional[str] = None
    opened_by_user_id: Optional[int] = None
    validated_by_user_id: Optional[int] = None
    validated_at: Optional[datetime] = None
    version: int
    created_at: datetime
    updated_at: datetime


# ── Incident ───────────────────────────────────────────────────

class IncidentCreate(BaseModel):
    incident_type: str
    description: str
    severity: IncidentSeverity = IncidentSeverity.MEDIA


class IncidentUpdate(BaseModel):
    resolved: Optional[bool] = None
    resolution_comment: Optional[str] = None


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sample_id: int
    incident_type: str
    description: str
    severity: IncidentSeverity
    created_by_user_id: Optional[int] = None
    resolved: bool
    resolved_at: Optional[datetime] = None
    resolution_comment: Optional[str] = None
    created_at: datetime


# ── Notification ───────────────────────────────────────────────

class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    notification_type: str
    sample_id: Optional[int] = None
    panel_study_id: Optional[int] = None
    message: str
    target_role: Optional[str] = None
    target_user_id: Optional[int] = None
    status: NotificationStatus
    created_at: datetime
    displayed_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by_user_id: Optional[int] = None


# ── Audit ──────────────────────────────────────────────────────

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    entity_name: str
    entity_id: str
    action: str
    field_name: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    user_id: Optional[int] = None
    source_client: Optional[str] = None
    created_at: datetime


# ── Composite: full sample creation payload ────────────────────

class FullSampleCreate(BaseModel):
    """Composite payload for creating a sample with patient, request, and panels."""
    patient: PatientCreate
    request: RequestCreate
    sample: SampleCreate
    initial_panels: list[PanelStudyCreate] = []


# Fix forward reference
SampleDetail.model_rebuild()
