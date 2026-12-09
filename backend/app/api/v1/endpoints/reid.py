"""Read ranked candidates and retry a failed model load without restarting video."""
from fastapi import APIRouter, HTTPException
from app.schemas.reid import ReIDStatus, ReviewRequest
from app.services.reid.service import reid_service

router = APIRouter(prefix="/reid", tags=["Person Re-identification"])


@router.get("/status", response_model=ReIDStatus)
def get_reid_status():
    return reid_service.snapshot()


@router.post("/retry", response_model=ReIDStatus)
def retry_reid():
    return reid_service.retry()


@router.post("/recording/confirm", response_model=ReIDStatus)
def confirm_recording(request: ReviewRequest):
    try:
        return reid_service.confirm_recording(request)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/recording/release", response_model=ReIDStatus)
def release_recording(request: ReviewRequest):
    return reid_service.release_recording(request)
