"""
FastAPI Application Entrypoint for Drone Aerial Person Detection System.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.api.v1.endpoints import ws
from app.core.constants import API_CONTRACT_VERSION
from app.schemas.config import HealthResponse
from app.core.config import SNAPSHOTS_DIR, RECORDINGS_DIR, API_HOST, API_PORT, API_RELOAD
from app.services.reid.service import reid_service
from app.services.drone_control.controller import drone_movement_controller


@asynccontextmanager
async def lifespan(application):
    yield
    drone_movement_controller.close()
    reid_service.close()

app = FastAPI(
    lifespan=lifespan,
    title="AERO-GUARD Aerial Vision API",
    description="Decoupled Real-Time Aerial Person Detection and Tracking Microservice",
    version="2.0.0"
)

# Enable CORS for cross-origin frontend clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API v1 routes under /api prefix and WebSocket at root & /api
app.include_router(api_router, prefix="/api")
app.include_router(ws.router)

@app.get("/")
def get_root():
    return {
        "service": "AERO-GUARD Aerial Vision API",
        "version": "2.0.0",
        "status": "online",
        "docs": "/docs",
        "health": "/api/health"
    }

@app.get("/health", response_model=HealthResponse)
@app.get("/api/health", response_model=HealthResponse)
def get_health():
    return {
        "status": "online",
        "service": "AERO-GUARD Drone Aerial Detection Microservice",
        "timestamp": datetime.now().isoformat(),
        "contract_version": API_CONTRACT_VERSION,
    }

# Mount static snapshots & recordings
if os.path.exists(SNAPSHOTS_DIR):
    app.mount("/snapshots", StaticFiles(directory=SNAPSHOTS_DIR), name="snapshots")

if os.path.exists(RECORDINGS_DIR):
    app.mount("/recordings", StaticFiles(directory=RECORDINGS_DIR), name="recordings")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=API_RELOAD)
