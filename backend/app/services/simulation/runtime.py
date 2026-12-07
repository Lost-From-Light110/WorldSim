"""Live Simulation Runtime Manager — per-simulation locks, auto-play loop, and WebSocket broadcast."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.database import SessionLocal
from app.db.repository import SimulationRepository
from app.models.orm import SimulationEventORM
from app.schemas.simulation import SimulationEventResponse, SimulationSettings
from app.services.llm.factory import get_llm_provider
from app.services.simulation.engine.turn_engine import SimulationEngine, TurnExecutionResult


def _serialize_event(ev: SimulationEventORM) -> dict[str, Any]:
    return SimulationEventResponse(
        id=ev.id,
        simulation_id=ev.simulation_id,
        turn_number=ev.turn_number,
        sequence_number=ev.sequence_number,
        event_type=ev.event_type,  # type: ignore[arg-type]
        title=ev.title,
        narration=ev.narration,
        involved_entities=ev.involved_entities,
        action_data=ev.action_data,
        outcome=ev.outcome,
        applied_effects=ev.applied_effects,
        related_events=ev.related_events,
        created_at=ev.created_at,
    ).model_dump(mode="json")


class SimulationRuntimeManager:
    """Coordinates live execution, concurrency locking, and WebSocket fan-out."""

    def __init__(
        self,
        *,
        session_factory: Callable[[], Session] = SessionLocal,
        settings: Settings | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings or get_settings()
        self._locks: dict[str, asyncio.Lock] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._sockets: dict[str, set[WebSocket]] = defaultdict(set)

    def get_lock(self, simulation_id: str) -> asyncio.Lock:
        if simulation_id not in self._locks:
            self._locks[simulation_id] = asyncio.Lock()
        return self._locks[simulation_id]

    async def connect_ws(self, simulation_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._sockets[simulation_id].add(websocket)

    def disconnect_ws(self, simulation_id: str, websocket: WebSocket) -> None:
        self._sockets[simulation_id].discard(websocket)

    async def broadcast(self, simulation_id: str, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._sockets.get(simulation_id, set())):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._sockets[simulation_id].discard(ws)

    def is_running(self, simulation_id: str) -> bool:
        task = self._tasks.get(simulation_id)
        return task is not None and not task.done()

    async def step_once(self, simulation_id: str, db: Session | None = None) -> TurnExecutionResult:
        """Advance exactly one simulation turn safely under the per-simulation lock."""
        lock = self.get_lock(simulation_id)
        async with lock:
            own_session = db is None
            session = db if db is not None else self._session_factory()
            try:
                repo = SimulationRepository(session)
                sim = repo.get_simulation(simulation_id)
                if sim is None:
                    raise ValueError("Simulation not found.")

                await self.broadcast(
                    simulation_id,
                    {"type": "turn_started", "next_turn": sim.current_turn + 1},
                )

                engine = SimulationEngine(llm=get_llm_provider(self._settings))
                result = await engine.execute_turn(session, simulation_id)

                # Refresh status after turn
                sim_refreshed = repo.get_simulation(simulation_id)
                status_str = sim_refreshed.status if sim_refreshed else "paused"

                await self.broadcast(
                    simulation_id,
                    {
                        "type": "turn_completed",
                        "turn_number": result.turn_number,
                        "status": status_str,
                        "world_state": result.world_state.model_dump(mode="json"),
                        "events": [_serialize_event(ev) for ev in result.events],
                    },
                )
                return result
            except Exception as exc:
                await self.broadcast(
                    simulation_id,
                    {"type": "error", "message": str(exc)},
                )
                raise
            finally:
                if own_session:
                    session.close()

    async def start(self, simulation_id: str, db: Session) -> str:
        """Start or resume automatic turn progression."""
        repo = SimulationRepository(db)
        sim = repo.get_simulation(simulation_id)
        if sim is None:
            raise ValueError("Simulation not found.")
        if sim.status in ("completed", "stopped"):
            raise ValueError(f"Cannot start a simulation that is already '{sim.status}'.")

        repo.update_status(sim, "running")
        await self.broadcast(
            simulation_id,
            {"type": "status_changed", "status": "running", "current_turn": sim.current_turn},
        )

        if not self.is_running(simulation_id):
            self._tasks[simulation_id] = asyncio.create_task(self._auto_loop(simulation_id))

        return "running"

    async def pause(self, simulation_id: str, db: Session) -> str:
        """Pause automatic progression immediately."""
        task = self._tasks.pop(simulation_id, None)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        repo = SimulationRepository(db)
        sim = repo.get_simulation(simulation_id)
        if sim is None:
            raise ValueError("Simulation not found.")
        if sim.status not in ("completed", "stopped"):
            repo.update_status(sim, "paused")

        await self.broadcast(
            simulation_id,
            {"type": "status_changed", "status": sim.status, "current_turn": sim.current_turn},
        )
        return sim.status

    async def stop(self, simulation_id: str, db: Session) -> str:
        """Stop the simulation permanently (ready for Aftermath report)."""
        task = self._tasks.pop(simulation_id, None)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        repo = SimulationRepository(db)
        sim = repo.get_simulation(simulation_id)
        if sim is None:
            raise ValueError("Simulation not found.")
        repo.update_status(sim, "stopped")

        await self.broadcast(
            simulation_id,
            {"type": "status_changed", "status": "stopped", "current_turn": sim.current_turn},
        )
        return "stopped"

    async def _auto_loop(self, simulation_id: str) -> None:
        try:
            while True:
                session = self._session_factory()
                try:
                    repo = SimulationRepository(session)
                    sim = repo.get_simulation(simulation_id)
                    if sim is None or sim.status != "running":
                        break
                    sim_settings = SimulationSettings.model_validate(sim.simulation_settings)
                    if sim.current_turn >= sim_settings.max_turns:
                        repo.update_status(sim, "completed")
                        await self.broadcast(
                            simulation_id,
                            {
                                "type": "status_changed",
                                "status": "completed",
                                "current_turn": sim.current_turn,
                            },
                        )
                        break
                    delay = sim_settings.speed_seconds
                finally:
                    session.close()

                await self.step_once(simulation_id)
                await asyncio.sleep(delay)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Auto-play loop error for simulation %s", simulation_id)
            session = self._session_factory()
            try:
                repo = SimulationRepository(session)
                sim = repo.get_simulation(simulation_id)
                if sim is not None and sim.status == "running":
                    repo.update_status(sim, "paused")
            finally:
                session.close()
            await self.broadcast(
                simulation_id,
                {"type": "error", "message": f"Simulation paused due to error: {exc}"},
            )

    def recover_stale_running_simulations(self) -> int:
        """Mark any simulations left in 'running' status from a prior process as 'paused'."""
        session = self._session_factory()
        try:
            repo = SimulationRepository(session)
            recovered = 0
            for sim in repo.list_simulations(limit=500):
                if sim.status == "running" and not self.is_running(sim.id):
                    repo.update_status(sim, "paused")
                    recovered += 1
            return recovered
        finally:
            session.close()

    async def shutdown(self) -> None:
        running_ids = list(self._tasks.keys())
        for task in list(self._tasks.values()):
            if not task.done():
                task.cancel()
        for task in list(self._tasks.values()):
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass
        self._tasks.clear()

        # Persist 'paused' status in SQLite so restarted servers never show stale 'running' state
        session = self._session_factory()
        try:
            repo = SimulationRepository(session)
            for sim_id in running_ids:
                sim = repo.get_simulation(sim_id)
                if sim is not None and sim.status == "running":
                    repo.update_status(sim, "paused")
        finally:
            session.close()


runtime_manager = SimulationRuntimeManager()
