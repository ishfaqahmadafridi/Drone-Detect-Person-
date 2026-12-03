"""Drone mode (Manual / Auto) and the automatic follow mission's live status."""
from fastapi import APIRouter

from app.schemas.autopilot import AutopilotStatus, FlightModeRequest
from app.services.autopilot.service import autopilot_service

router = APIRouter(prefix="/autopilot", tags=["Drone Mode & Auto Follow"])


@router.get("/status", response_model=AutopilotStatus)
def get_status():
    return autopilot_service.status()


@router.post("/mode", response_model=AutopilotStatus)
def set_mode(request: FlightModeRequest):
    return autopilot_service.set_mode(request.mode)


@router.post("/emergency", response_model=AutopilotStatus)
def emergency():
    return autopilot_service.emergency()
