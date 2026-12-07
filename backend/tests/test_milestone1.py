"""Milestone 1 tests: Health, Core Data Models, Scenario Compiler, and Persistence."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, create_db_engine, get_db
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_worldsim.db"
    test_engine = create_db_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)

    app = create_app(init_database=False)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    test_engine.dispose()


def test_health_endpoint(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["app"] == "WorldSim"
    assert body["llm_provider"] == "mock"
    assert body["llm_configured"] is True


@pytest.mark.parametrize(
    "prompt,expected_entity_ids",
    [
        (
            "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War.",
            {"goku", "saitama", "naruto"},
        ),
        (
            "Two medieval kingdoms with different military strengths, resources and political objectives enter a war.",
            {"kingdom_valenhold", "kingdom_aurelia"},
        ),
        (
            "Ten people are stranded on Mars with limited supplies and no immediate means of communication.",
            {"cmdr_elena_vasquez", "eng_marcus_chen"},
        ),
    ],
)
def test_scenario_compiler_reference_scenarios(client: TestClient, prompt: str, expected_entity_ids: set[str]):
    res = client.post("/api/worlds/preview", json={"prompt": prompt})
    assert res.status_code == 200
    data = res.json()
    spec = data["specification"]
    assert spec["title"]
    assert spec["setting"]
    assert len(spec["world_rules"]) >= 2
    assert len(spec["assumptions"]) >= 1
    entity_ids = {e["id"] for e in spec["entities"]}
    assert expected_entity_ids.issubset(entity_ids)


def test_scenario_compiler_arbitrary_custom_prompt(client: TestClient):
    prompt = "NovaCorp and TitanSoft fight an aggressive price war over orbital internet satellites."
    res = client.post("/api/worlds/preview", json={"prompt": prompt})
    assert res.status_code == 200
    spec = res.json()["specification"]
    assert len(spec["entities"]) >= 2
    assert spec["is_real_world_hypothetical"] is True


def test_create_and_persist_simulation(client: TestClient):
    prompt = "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    preview = client.post("/api/worlds/preview", json={"prompt": prompt}).json()

    # User edits the preview before starting (customise title and add a rule)
    spec = preview["specification"]
    spec["title"] = "Custom Ninja War Convergence"

    create_res = client.post(
        "/api/simulations",
        json={"prompt": prompt, "specification": spec, "seed": 4242},
    )
    assert create_res.status_code == 201
    sim = create_res.json()
    sim_id = sim["id"]
    assert sim["title"] == "Custom Ninja War Convergence"
    assert sim["seed"] == 4242
    assert sim["status"] == "ready"
    assert sim["current_turn"] == 0
    assert "goku" in sim["world_state"]["entities"]

    # List simulations returns it
    list_res = client.get("/api/simulations")
    assert list_res.status_code == 200
    assert any(item["id"] == sim_id for item in list_res.json())

    # Initial world event is recorded
    events_res = client.get(f"/api/simulations/{sim_id}/events")
    assert events_res.status_code == 200
    events = events_res.json()
    assert len(events) == 1
    assert events[0]["event_type"] == "world"
    assert events[0]["turn_number"] == 0

    # Entities endpoint returns universal entities
    ent_res = client.get(f"/api/simulations/{sim_id}/entities")
    assert ent_res.status_code == 200
    assert len(ent_res.json()) == 3


def test_not_found_returns_404(client: TestClient):
    res = client.get("/api/simulations/nonexistent-id")
    assert res.status_code == 404


def test_delete_single_and_clear_all_simulations(client: TestClient):
    prompt = "Elon Musk and Jensen Huang swap companies."
    spec = client.post("/api/worlds/preview", json={"prompt": prompt}).json()["specification"]

    s1 = client.post("/api/simulations", json={"prompt": prompt, "specification": spec}).json()["id"]
    s2 = client.post("/api/simulations", json={"prompt": prompt, "specification": spec}).json()["id"]
    s3 = client.post("/api/simulations", json={"prompt": prompt, "specification": spec}).json()["id"]

    # Delete one
    del_one = client.delete(f"/api/simulations/{s1}")
    assert del_one.status_code == 200
    assert del_one.json()["deleted"] is True
    assert client.get(f"/api/simulations/{s1}").status_code == 404
    assert len(client.get("/api/simulations").json()) == 2

    # Clear all remaining
    clear_res = client.delete("/api/simulations")
    assert clear_res.status_code == 200
    assert clear_res.json()["deleted_count"] == 2
    assert client.get("/api/simulations").json() == []
    assert s2 != s3
