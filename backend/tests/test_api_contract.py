"""The frontend and backend must agree on the API contract version, so a stale backend is detected, not guessed."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.constants import API_CONTRACT_VERSION
from main import app

FRONTEND_CONSTANTS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "constants" / "tactical.ts"


def test_health_reports_the_contract_version():
    body = TestClient(app).get("/api/health").json()
    assert body["contract_version"] == API_CONTRACT_VERSION
    assert body["status"] == "online"


def test_frontend_expects_the_same_contract_version():
    match = re.search(r"expectedVersion:\s*(\d+)", FRONTEND_CONSTANTS.read_text(encoding="utf-8"))
    assert match, "API_CONTRACT.expectedVersion is missing from frontend/src/constants/tactical.ts"
    assert int(match.group(1)) == API_CONTRACT_VERSION
