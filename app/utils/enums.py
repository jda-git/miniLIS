"""
miniLIS — Domain enumerations.
"""
import enum


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    RECEPCION = "RECEPCION"
    INFORMADOR = "INFORMADOR"


class SampleStatus(str, enum.Enum):
    RECIBIDA = "RECIBIDA"
    PENDIENTE_PROCESADO = "PENDIENTE_PROCESADO"
    EN_ESTUDIO = "EN_ESTUDIO"
    PENDIENTE_INFORME = "PENDIENTE_INFORME"
    INFORMADA = "INFORMADA"
    INFORMADA_CON_INCIDENCIA = "INFORMADA_CON_INCIDENCIA"
    CANCELADA = "CANCELADA"
    RECHAZADA = "RECHAZADA"


class PanelStatus(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    EN_CURSO = "EN_CURSO"
    COMPLETADO = "COMPLETADO"
    CANCELADO = "CANCELADO"


class PanelOrigin(str, enum.Enum):
    INITIAL_REQUEST = "INITIAL_REQUEST"
    ADDED_FROM_REPORT = "ADDED_FROM_REPORT"


class ReportStatus(str, enum.Enum):
    NO_INICIADO = "NO_INICIADO"
    BORRADOR = "BORRADOR"
    VALIDADO = "VALIDADO"
    EMITIDO = "EMITIDO"


class NotificationStatus(str, enum.Enum):
    CREADA = "CREADA"
    MOSTRADA = "MOSTRADA"
    LEIDA = "LEIDA"
    RECONOCIDA = "RECONOCIDA"


class IncidentSeverity(str, enum.Enum):
    BAJA = "BAJA"
    MEDIA = "MEDIA"
    ALTA = "ALTA"
    CRITICA = "CRITICA"


class Priority(str, enum.Enum):
    URGENTE = "URGENTE"
    NORMAL = "NORMAL"
    BAJA = "BAJA"
