"""FastAPI entrypoint for NeuroCare-BCI: BCI Enabled Smart Hospital Management System."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import get_settings
from backend.app.core.exceptions import register_exception_handlers
from backend.app.core.logging import configure_logging
from backend.app.routers import (
    appointments,
    auth,
    bci,
    billing,
    dashboard,
    health,
    icu,
    patients,
)

settings = get_settings()
configure_logging(settings.LOG_LEVEL)
logger = logging.getLogger("backend.main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting %s (%s)", settings.APP_NAME, settings.APP_ENV)
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Academic prototype backend combining an offline motor-execution EEG BCI pipeline "
        "with smart hospital management modules (Patients, Appointments, ICU Beds, Billing). "
        "Not a medical device."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(patients.router)
app.include_router(appointments.router)
app.include_router(icu.router)
app.include_router(billing.router)
app.include_router(bci.router)
