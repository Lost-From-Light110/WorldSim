"""Milestone 2 tests: Agent System, 8-Step Engine, Resolvers, Rules Invariants, and Live Controls."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.api.routes import get_runtime
from app.db.database import Base, create_db_engine, get_db
from app.main import create_app
from app.schemas.actions import ActionProposal, EffectModel
from app.schemas.world import WorldRuleModel, WorldState
from app.services.agents.manager import AgentManager
from app.services.llm.mock_provider import MockLLMProvider
from app.services.simulation.engine.state_manager import StateManager
from app.services.simulation.engine.turn_engine import SimulationEngine
from app.services.simulation.rules.validator import WorldRulesValidator
from app.services.simulation.runtime import SimulationRuntimeManager


@pytest.fixture()
def env(tmp_path: Path):
    db_file = tmp_path / "test_worldsim_m2.db"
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

    with TestClient(app) as client:
        yield client, TestingSessionLocal, test_runtime

    test_engine.dispose()


def _create_sim_from_prompt(client: TestClient, prompt: str, seed: int = 101) -> dict:
    preview = client.post("/api/worlds/preview", json={"prompt": prompt}).json()
    res = client.post(
        "/api/simulations",
        json={"prompt": prompt, "specification": preview["specification"], "seed": seed},
    )
    assert res.status_code == 201
    return res.json()


@pytest.mark.parametrize(
    "prompt",
    [
        "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War.",
        "Two medieval kingdoms with different military strengths, resources and political objectives enter a war.",
        "Ten people are stranded on Mars with limited supplies and no immediate means of communication.",
    ],
)
def test_three_reference_scenarios_run_multi_turn(env, prompt: str):
    client, _, _ = env
    sim = _create_sim_from_prompt(client, prompt, seed=777)
    sim_id = sim["id"]

    # Step Turn 1
    r1 = client.post(f"/api/simulations/{sim_id}/step")
    assert r1.status_code == 200
    s1 = r1.json()
    assert s1["current_turn"] == 1

    events_t1 = client.get(f"/api/simulations/{sim_id}/events").json()
    assert len(events_t1) > 1
    t1_snapshot_ids = [e["id"] for e in events_t1]
    t1_narrations = [e["narration"] for e in events_t1]

    # Step Turn 2
    r2 = client.post(f"/api/simulations/{sim_id}/step")
    assert r2.status_code == 200
    s2 = r2.json()
    assert s2["current_turn"] == 2

    # Previous events remain unchanged
    events_t2 = client.get(f"/api/simulations/{sim_id}/events").json()
    assert len(events_t2) > len(events_t1)
    assert [e["id"] for e in events_t2[: len(t1_snapshot_ids)]] == t1_snapshot_ids
    assert [e["narration"] for e in events_t2[: len(t1_narrations)]] == t1_narrations

    # Snapshots exist for turns 0, 1, 2
    snaps = client.get(f"/api/simulations/{sim_id}/snapshots").json()
    assert [sn["turn_number"] for sn in snaps] == [0, 1, 2]

    # Agents recorded bounded memories
    entities = s2["world_state"]["entities"].values()
    assert any(len(ent["memory"]) > 0 for ent in entities)


def test_scoped_perception_hides_other_agents_private_memory(env):
    client, _, _ = env
    sim = _create_sim_from_prompt(
        client, "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    )
    state = WorldState.model_validate(sim["world_state"])
    state.entities["naruto"].known_information.append("SECRET_KONOHA_CIPHER")

    mgr = AgentManager()
    goku_view = mgr.build_scoped_perception(state, state.entities["goku"])
    serialized = str(goku_view)
    assert "SECRET_KONOHA_CIPHER" not in serialized
    assert goku_view["self"]["id"] == "goku"


def test_rules_validator_rejects_invalid_and_inactive_actions(env):
    client, _, _ = env
    sim = _create_sim_from_prompt(
        client, "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    )
    state = WorldState.model_validate(sim["world_state"])
    validator = WorldRulesValidator()

    # Eliminated entity cannot act
    state.entities["naruto"].status = "eliminated"
    res_dead = validator.validate_action(
        state,
        ActionProposal(actor_id="naruto", action_description="Attack Goku", action_type="combat", target_ids=["goku"]),
    )
    assert not res_dead.is_valid
    assert "eliminated" in (res_dead.reason or "")

    # Insufficient resource rejected
    state.entities["goku"].resources["ki"].amount = 5.0
    res_cost = validator.validate_action(
        state,
        ActionProposal(
            actor_id="goku",
            action_description="Fire Kamehameha",
            action_type="combat",
            ability_name="Kamehameha",
            target_ids=["saitama"],
        ),
    )
    assert not res_cost.is_valid
    assert "Insufficient 'ki'" in (res_cost.reason or "")

    # Declarative world rule blocks prohibited ability
    state.entities["goku"].resources["ki"].amount = 100.0
    state.world_rules.append(
        WorldRuleModel(
            id="ban_kamehameha",
            name="No Energy Beams",
            description="Kamehameha is banned in this arena.",
            rule_type="restriction",
            blocked_abilities=["Kamehameha"],
        )
    )
    res_rule = validator.validate_action(
        state,
        ActionProposal(
            actor_id="goku",
            action_description="Fire Kamehameha",
            action_type="combat",
            ability_name="Kamehameha",
            target_ids=["saitama"],
        ),
    )
    assert not res_rule.is_valid
    assert "No Energy Beams" in (res_rule.reason or "")


def test_resources_never_drop_below_minimum(env):
    client, _, _ = env
    sim = _create_sim_from_prompt(
        client, "Ten people are stranded on Mars with limited supplies and no immediate means of communication."
    )
    state = WorldState.model_validate(sim["world_state"])
    sm = StateManager()

    # Attempt to spend more oxygen than available -> validator rejects effect
    committed = sm.apply_effects(
        state,
        [
            EffectModel(
                effect_type="consume_resource",
                target_entity_id="cmdr_elena_vasquez",
                key="oxygen",
                numeric_delta=-500.0,
            )
        ],
    )
    assert committed == []
    assert state.entities["cmdr_elena_vasquez"].resources["oxygen"].amount >= 0.0


@pytest.mark.asyncio
async def test_narration_cannot_mutate_world_state(env):
    client, SessionLocal, _ = env
    sim = _create_sim_from_prompt(
        client, "Two medieval kingdoms with different military strengths, resources and political objectives enter a war."
    )
    sim_id = sim["id"]

    db = SessionLocal()
    try:
        engine = SimulationEngine(llm=MockLLMProvider())
        # Execute turn with an invalid action: state must NOT change except turn counter & memory
        before_treasury = sim["world_state"]["entities"]["kingdom_valenhold"]["resources"]["treasury"]["amount"]
        result = await engine.execute_turn(
            db,
            sim_id,
            override_proposals=[
                ActionProposal(
                    actor_id="kingdom_valenhold",
                    action_description="Overspend treasury",
                    action_type="economy",
                    resource_costs={"treasury": 99999},
                )
            ],
        )
        assert result.events[0].outcome == "invalid"
        assert result.world_state.entities["kingdom_valenhold"].resources["treasury"].amount == before_treasury
    finally:
        db.close()


def test_play_pause_resume_stop_controls(env):
    client, _, _ = env
    sim = _create_sim_from_prompt(
        client, "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    )
    sim_id = sim["id"]

    # Adjust speed
    patch = client.patch(
        f"/api/simulations/{sim_id}/settings",
        json={"speed_seconds": 1.0, "max_turns": 20},
    )
    assert patch.status_code == 200
    assert patch.json()["settings"]["speed_seconds"] == 1.0

    # Start -> Pause -> Resume -> Stop
    assert client.post(f"/api/simulations/{sim_id}/start").json()["status"] == "running"
    paused = client.post(f"/api/simulations/{sim_id}/pause").json()
    assert paused["status"] == "paused"

    assert client.post(f"/api/simulations/{sim_id}/resume").json()["status"] == "running"
    stopped = client.post(f"/api/simulations/{sim_id}/stop").json()
    assert stopped["status"] == "stopped"

    # Stepping a stopped simulation returns 400
    assert client.post(f"/api/simulations/{sim_id}/step").status_code == 400


def test_eliminated_entity_cannot_be_reactivated_and_bounds_enforced(env):
    client, _, _ = env
    sim = _create_sim_from_prompt(
        client, "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    )
    state = WorldState.model_validate(sim["world_state"])
    validator = WorldRulesValidator()
    sm = StateManager(validator)

    # Eliminate Naruto
    state.entities["naruto"].status = "eliminated"

    # Cannot reactivate via activate_entity or change_status
    assert not validator.validate_effect(
        state, EffectModel(effect_type="activate_entity", target_entity_id="naruto")
    ).is_valid
    assert not validator.validate_effect(
        state, EffectModel(effect_type="change_status", target_entity_id="naruto", value="active")
    ).is_valid
    committed = sm.apply_effects(
        state,
        [
            EffectModel(effect_type="activate_entity", target_entity_id="naruto"),
            EffectModel(effect_type="change_status", target_entity_id="naruto", value="active"),
        ],
    )
    assert committed == []
    assert state.entities["naruto"].status == "eliminated"

    # move_entity to nonexistent location is rejected
    assert not validator.validate_effect(
        state, EffectModel(effect_type="move_entity", target_entity_id="goku", value="made_up_place")
    ).is_valid

    # set_attribute rejects absurd values and clamps bounded attributes
    assert not validator.validate_effect(
        state, EffectModel(effect_type="set_attribute", target_entity_id="goku", key="strength", value=1e12)
    ).is_valid
    sm.apply_effects(
        state,
        [EffectModel(effect_type="set_attribute", target_entity_id="goku", key="durability", value=250.0)],
    )
    assert state.entities["goku"].attributes["durability"] == 100.0


@pytest.mark.asyncio
async def test_runtime_shutdown_persists_paused_status(env):
    client, SessionLocal, test_runtime = env
    sim = _create_sim_from_prompt(
        client, "Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War."
    )
    sim_id = sim["id"]

    # Mark running and register a task, then shut down
    db = SessionLocal()
    try:
        await test_runtime.start(sim_id, db)
    finally:
        db.close()

    await test_runtime.shutdown()

    # Persisted status must now be 'paused', never stale 'running'
    after = client.get(f"/api/simulations/{sim_id}").json()
    assert after["status"] == "paused"
