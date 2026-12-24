import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_SERVICE_TOKEN", "test-token")
    keys = ("GEMINI_API_KEY", "E2B_API_KEY", "VIRUSTOTAL_API_KEY", "CLOUDFLARE_API_TOKEN")
    for key in keys:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(main, "limiter", main.Limiter())
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()
