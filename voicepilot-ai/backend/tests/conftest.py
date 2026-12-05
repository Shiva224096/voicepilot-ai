import os
import sys
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.mkdtemp(prefix="voicepilot-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp, 'test.db').as_posix()}"
os.environ["REPORTS_DIR"] = str(Path(_tmp, "reports"))
os.environ["GEMINI_API_KEY"] = ""          # deterministic offline engine for tests
os.environ["DELIVERY_MODE"] = "simulated"
os.environ["PUBLIC_DEMO"] = "false"         # public-mode tests switch it on explicitly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def client():
    with TestClient(app) as c:
        yield c


def login(client, name: str) -> dict:
    users = client.get("/api/auth/users").json()
    uid = next(u["id"] for u in users if u["name"] == name)
    tok = client.post("/api/auth/login", json={"user_id": uid}).json()["token"]
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="session")
def owner(client):
    return login(client, "Anil Sharma")
