"""Persistence repository for simulations, events, snapshots, and interventions."""

from __future__ import annotations

import random
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.orm import (
    InterventionORM,
    SimulationEventORM,
    SimulationORM,
    WorldSnapshotORM,
)
from app.schemas.simulation import SimulationSettings
from app.schemas.world import WorldSpecification, WorldState


class SimulationRepository:
    """Data-access layer for WorldSim SQLite persistence."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_simulation(
        self,
        *,
        prompt: str,
        specification: WorldSpecification,
        settings: SimulationSettings,
        seed: int | None = None,
    ) -> SimulationORM:
        sim_id = str(uuid.uuid4())
        resolved_seed = seed if seed is not None else random.SystemRandom().randint(1, 2**31 - 1)
        initial_state = WorldState.from_specification(specification)

        sim = SimulationORM(
            id=sim_id,
            title=specification.title,
            description=specification.description,
            prompt=prompt,
            status="ready",
            current_turn=0,
            world_specification=specification.model_dump(mode="json"),
            current_world_state=initial_state.model_dump(mode="json"),
            simulation_settings=settings.model_dump(mode="json"),
            seed=resolved_seed,
        )
        self.db.add(sim)

        # Persist Turn 0 snapshot so history & replay always have an authoritative baseline
        snapshot = WorldSnapshotORM(
            id=str(uuid.uuid4()),
            simulation_id=sim_id,
            turn_number=0,
            world_state=initial_state.model_dump(mode="json"),
        )
        self.db.add(snapshot)

        # Record initial world-creation event
        init_event = SimulationEventORM(
            id=str(uuid.uuid4()),
            simulation_id=sim_id,
            turn_number=0,
            sequence_number=1,
            event_type="world",
            title=f"World Initialised — {specification.title}",
            narration=(
                f"{specification.setting} "
                + (" ".join(specification.starting_conditions) if specification.starting_conditions else "")
            ).strip(),
            involved_entities=[e.id for e in specification.entities],
            action_data={"type": "world_init", "seed": resolved_seed},
            outcome="success",
            applied_effects=[],
            related_events=[],
        )
        self.db.add(init_event)
        self.db.commit()
        self.db.refresh(sim)
        return sim

    def list_simulations(self, limit: int = 50) -> list[SimulationORM]:
        stmt = select(SimulationORM).order_by(SimulationORM.updated_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_simulation(self, simulation_id: str) -> SimulationORM | None:
        return self.db.get(SimulationORM, simulation_id)

    def update_simulation_state(
        self,
        sim: SimulationORM,
        *,
        world_state: WorldState,
        status: str | None = None,
        current_turn: int | None = None,
    ) -> SimulationORM:
        sim.current_world_state = world_state.model_dump(mode="json")
        if status is not None:
            sim.status = status
        if current_turn is not None:
            sim.current_turn = current_turn
        self.db.add(sim)
        self.db.commit()
        self.db.refresh(sim)
        return sim

    def update_status(self, sim: SimulationORM, status: str) -> SimulationORM:
        sim.status = status
        self.db.add(sim)
        self.db.commit()
        self.db.refresh(sim)
        return sim

    def add_event(
        self,
        *,
        simulation_id: str,
        turn_number: int,
        sequence_number: int,
        event_type: str,
        title: str,
        narration: str,
        involved_entities: list[str],
        action_data: dict[str, Any],
        outcome: str,
        applied_effects: list[dict[str, Any]],
        related_events: list[str] | None = None,
    ) -> SimulationEventORM:
        ev = SimulationEventORM(
            id=str(uuid.uuid4()),
            simulation_id=simulation_id,
            turn_number=turn_number,
            sequence_number=sequence_number,
            event_type=event_type,
            title=title,
            narration=narration,
            involved_entities=involved_entities,
            action_data=action_data,
            outcome=outcome,
            applied_effects=applied_effects,
            related_events=related_events or [],
        )
        self.db.add(ev)
        self.db.commit()
        self.db.refresh(ev)
        return ev

    def list_events(self, simulation_id: str) -> list[SimulationEventORM]:
        stmt = (
            select(SimulationEventORM)
            .where(SimulationEventORM.simulation_id == simulation_id)
            .order_by(SimulationEventORM.turn_number.asc(), SimulationEventORM.sequence_number.asc())
        )
        return list(self.db.scalars(stmt).all())

    def add_snapshot(self, *, simulation_id: str, turn_number: int, world_state: WorldState) -> WorldSnapshotORM:
        snap = WorldSnapshotORM(
            id=str(uuid.uuid4()),
            simulation_id=simulation_id,
            turn_number=turn_number,
            world_state=world_state.model_dump(mode="json"),
        )
        self.db.add(snap)
        self.db.commit()
        self.db.refresh(snap)
        return snap

    def list_snapshots(self, simulation_id: str) -> list[WorldSnapshotORM]:
        stmt = (
            select(WorldSnapshotORM)
            .where(WorldSnapshotORM.simulation_id == simulation_id)
            .order_by(WorldSnapshotORM.turn_number.asc())
        )
        return list(self.db.scalars(stmt).all())

    def add_intervention(
        self,
        *,
        simulation_id: str,
        turn_number: int,
        instruction: str,
        summary: str,
        applied_effects: list[dict[str, Any]],
        new_rules: list[dict[str, Any]],
    ) -> InterventionORM:
        item = InterventionORM(
            id=str(uuid.uuid4()),
            simulation_id=simulation_id,
            turn_number=turn_number,
            instruction=instruction,
            summary=summary,
            applied_effects=applied_effects,
            new_rules=new_rules,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def save_aftermath(self, sim: SimulationORM, report: dict[str, Any]) -> SimulationORM:
        sim.aftermath_report = report
        self.db.add(sim)
        self.db.commit()
        self.db.refresh(sim)
        return sim

    def delete_simulation(self, simulation_id: str) -> bool:
        sim = self.get_simulation(simulation_id)
        if sim is None:
            return False
        self.db.delete(sim)
        self.db.commit()
        return True

    def delete_all_simulations(self) -> int:
        sims = self.list_simulations(limit=1000)
        count = len(sims)
        for sim in sims:
            self.db.delete(sim)
        self.db.commit()
        return count
