"""
miniLIS — FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine, Base
from app.core.logging_config import setup_logging
from app.core.security import hash_password

# Import all models so Base.metadata knows about them
from app.models import *  # noqa: F401, F403

from app.api.routes_auth import router as auth_router
from app.api.routes_users import router as users_router
from app.api.routes_samples import router as samples_router
from app.api.routes_reports import router as reports_router
from app.api.routes_incidents import router as incidents_router
from app.api.routes_notifications import router as notifications_router
from app.api.routes_audit import router as audit_router

from app.api.routes_ws import router as ws_router

setup_logging()

app = FastAPI(
    title="miniLIS — Citometría de Flujo",
    description="API central para la sección de citometría de flujo hematológica",
    version="1.0.0",
)

# CORS — allow all origins for internal network
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(samples_router)
app.include_router(reports_router)
app.include_router(incidents_router)
app.include_router(notifications_router)
app.include_router(audit_router)
app.include_router(ws_router)


@app.on_event("startup")
def on_startup():
    """Create tables and seed default admin user."""
    from loguru import logger
    from sqlalchemy.orm import Session

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created / verified")

    # Seed default admin if not exists
    from app.models.user import User as UserModel
    db = Session(bind=engine)
    try:
        if not db.query(UserModel).filter(UserModel.username == "admin").first():
            admin = UserModel(
                username="admin",
                full_name="Administrador",
                password_hash=hash_password("admin"),
                role="ADMIN",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            logger.info("Default admin user created (admin/admin)")
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}
