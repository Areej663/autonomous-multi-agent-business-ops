import os
import sys

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["LLM_PROVIDER"] = "gemini"
os.environ["LLM_API_KEY"] = ""
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient

from app import main
from app.database import Base, engine, init_db
from app.llm import LLMNotConfigured, get_provider
from app.config import get_settings
from app.planning import parse_plan


@pytest.fixture(scope="module")
def client():
    if os.path.exists("test.db"):
        os.remove("test.db")
    Base.metadata.drop_all(bind=engine)
    init_db()
    with TestClient(main.app) as c:
        yield c


def test_health_honest_status(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["version"] == "Phase 1 foundation v0.1.0"
    assert data["llm"]["provider"] == "gemini"
    assert data["llm"]["configured"] is False  # no key in tests: honest
    assert data["database"]["connected"] is True


def test_goal_crud(client):
    r = client.post("/goals", json={"title": "Grow store sales", "description": "Q1"})
    assert r.status_code == 201
    goal = r.json()
    assert goal["status"] == "created"
    assert client.get(f"/goals/{goal['id']}").status_code == 200
    assert any(g["id"] == goal["id"] for g in client.get("/goals").json())
    assert client.get("/goals/99999").status_code == 404


def test_plan_without_key_fails_honestly(client):
    goal = client.post("/goals", json={"title": "No key goal"}).json()
    r = client.post(f"/goals/{goal['id']}/plan")
    assert r.status_code == 503
    assert "LLM not configured" in r.json()["detail"]
    saved = client.get(f"/goals/{goal['id']}").json()
    assert saved["status"] == "failed"
    assert saved["tasks"] == []  # no fake plan invented


def test_plan_with_mocked_llm(client, monkeypatch):
    fake = '[{"title":"Research competitors","description":"Web research","assigned_agent":"research"},' \
           '{"title":"Analyze sales CSV","description":"Numbers","assigned_agent":"data_analyst"},' \
           '{"title":"Write report","description":"Summary","assigned_agent":"report_writer"}]'
    monkeypatch.setattr(main, "run_planning", lambda s, t, d: parse_plan(fake))
    goal = client.post("/goals", json={"title": "Sales dropped"}).json()
    r = client.post(f"/goals/{goal['id']}/plan")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "planned"
    assert [t["assigned_agent"] for t in data["tasks"]] == ["research", "data_analyst", "report_writer"]
    assert data["runs"][-1]["status"] == "completed"


def test_parse_plan_rejects_garbage():
    with pytest.raises(Exception):
        parse_plan("Sorry, I cannot help with that.")


def test_unknown_provider_errors():
    os.environ["LLM_PROVIDER"] = "banana"
    try:
        with pytest.raises(LLMNotConfigured):
            get_provider(get_settings())
    finally:
        os.environ["LLM_PROVIDER"] = "gemini"
