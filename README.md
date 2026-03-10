# miniLIS — Sistema Central de Citometría de Flujo

API REST central para la sección de citometría de flujo hematológica. Coordina los puestos de **Registro de Muestras** e **Informes CMF**.

## Arquitectura

```
┌─────────────────────────────────┐
│     miniLIS (FastAPI/SQLite)    │
│     http://<servidor>:8000      │
└──────────┬──────────────────────┘
           │ REST API + WebSocket
     ┌─────┴─────┐
     │           │
┌────▼─────┐ ┌──▼──────────┐
│ Registro │ │ Informes CMF│
│ Muestras │ │ (x N puestos)│
│ (PySide6)│ │ (Tkinter)   │
└──────────┘ └─────────────┘
```

## Requisitos

- Python 3.11+
- Paquetes: `pip install -r requirements.txt`

## Instalación

```bash
cd mini_lis
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## Ejecución

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Usuario por defecto: **admin** / **admin**

## Endpoints principales

| Endpoint | Método | Descripción |
|---|---|---|
| `/health` | GET | Estado del servidor |
| `/auth/login` | POST | Autenticación (OAuth2) |
| `/samples` | GET/POST | Listado/creación de muestras |
| `/samples/pending` | GET | Muestras pendientes |
| `/samples/{id}/panels` | GET/POST | Paneles de una muestra |
| `/samples/{id}/report` | GET/POST | Informe de una muestra |
| `/reports/{id}/finalize` | POST | Finalizar informe |
| `/notifications/unread` | GET | Notificaciones pendientes |
| `/ws/notifications` | WS | Notificaciones en tiempo real |

## Configuración (.env)

```env
SECRET_KEY=supersecretkey
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
DATABASE_URL=sqlite:///./miniLIS.db
```

## Flujo de trabajo

1. **Recepción** registra muestra → estado `RECIBIDA`
2. **Informador** abre muestra pendiente → estado `EN_ESTUDIO`
3. Informador puede **añadir paneles** → notificación a Recepción
4. Informador **finaliza informe** → estado `INFORMADA` → notificación
