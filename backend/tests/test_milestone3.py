"""Milestone 3 tests: User Interventions, Auto-Completion, Aftermath Report, and Exports."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.api.routes import get_runtime
from app.db.database import Base, create_db_engine, get_db
from app.main import create_app
from app.services.simulation.runtime import SimulationRuntimeManager


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_worldsim_m3.db"
    test_engine = create_db_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    test_runtime = SimulationRuntimeManager(session_factory=TestingSessionLocal)

    app = create_app(init_database=False)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_runtime] = lambda: test_runtime

    with TestClient(app) as tc:
        yield tc

    test_engine.dispose()


def test_intervention_preview_apply_and_continue(client: TestClient):
    prompt = "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    preview = client.post("/api/worlds/preview", json={"prompt": prompt}).json()
    sim = client.post(
        "/api/simulations",
        json={"prompt": prompt, "specification": preview["specification"], "seed": 555},
    ).json()
    sim_id = sim["id"]

    # Step 1 turn first
    assert client.post(f"/api/simulations/{sim_id}/step").status_code == 200

    # Preview adding Madara
    iv_preview = client.post(
        f"/api/simulations/{sim_id}/interventions/preview",
        json={"instruction": "Madara absorbs the Ten-Tails and enters the battlefield."},
    )
    assert iv_preview.status_code == 200
    iv_data = iv_preview.json()
    assert iv_data["is_valid"] is True
    assert any(e["effect_type"] == "create_entity" for e in iv_data["effects"])

    # Apply the previewed intervention
    apply_res = client.post(
        f"/api/simulations/{sim_id}/interventions/apply",
        json={
            "instruction": iv_data["instruction"],
            "summary": iv_data["summary"],
            "effects": iv_data["effects"],
            "new_rules": iv_data["new_rules"],
        },
    )
    assert apply_res.status_code == 200
    updated_entities = apply_res.json()["world_state"]["entities"]
    assert "madara" in updated_entities

    # Intervention is recorded in the event feed
    events = client.get(f"/api/simulations/{sim_id}/events").json()
    assert any(e["event_type"] == "intervention" for e in events)

    # Simulation continues smoothly with the new entity participating
    step2 = client.post(f"/api/simulations/{sim_id}/step")
    assert step2.status_code == 200
    assert step2.json()["current_turn"] == 2


def test_aftermath_verdict_and_exports(client: TestClient):
    prompt = "Elon Musk and Jensen Huang swap companies for a year to see who makes more money."
    preview = client.post("/api/worlds/preview", json={"prompt": prompt}).json()
    sim = client.post(
        "/api/simulations",
        json={
            "prompt": prompt,
            "specification": preview["specification"],
            "settings": {"speed_seconds": 1.5, "max_turns": 2},
            "seed": 888,
        },
    ).json()
    sim_id = sim["id"]

    # Run to completion (max_turns = 2)
    client.post(f"/api/simulations/{sim_id}/step")
    final_step = client.post(f"/api/simulations/{sim_id}/step").json()
    assert final_step["status"] == "completed"

    # Fetch Aftermath Report
    res = client.get(f"/api/simulations/{sim_id}/results")
    assert res.status_code == 200
    report = res.json()
    assert report["winner"]
    assert report["overall_outcome"]
    assert report["total_turns"] == 2
    assert len(report["entity_outcomes"]) >= 2

    # Export Markdown
    md_res = client.get(f"/api/simulations/{sim_id}/export?format=markdown")
    assert md_res.status_code == 200
    assert "# " in md_res.text
    assert "Winner" in md_res.text

    # Export JSON
    json_res = client.get(f"/api/simulations/{sim_id}/export?format=json")
    assert json_res.status_code == 200
    bundle = json_res.json()
    assert "aftermath" in bundle and "events" in bundle
