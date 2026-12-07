"""REST API routes for WorldSim."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.database import get_db
from app.db.repository import SimulationRepository
from app.models.orm import SimulationORM
from app.schemas.simulation import (
    AftermathReport,
    CreateSimulationRequest,
    HealthResponse,
    InterventionApplyRequest,
    InterventionPreviewRequest,
    InterventionPreviewResponse,
    SimulationDetailResponse,
    SimulationEventResponse,
    SimulationSettings,
    SimulationSummaryResponse,
    WorldPreviewRequest,
    WorldPreviewResponse,
    WorldSnapshotResponse,
)
from app.schemas.world import EntityModel, WorldSpecification, WorldState
from app.services.interventions.interpreter import InterventionInterpreterService
from app.services.llm.base import LLMProvider, LLMProviderError
from app.services.llm.factory import get_llm_provider
from app.services.scenario.compiler import ScenarioCompilerService
from app.services.simulation.runtime import SimulationRuntimeManager, _serialize_event, runtime_manager
from app.services.simulation.summariser import OutcomeSummariserService

router = APIRouter(prefix="/api", tags=["worldsim"])
ws_router = APIRouter(tags=["worldsim-ws"])


def get_runtime() -> SimulationRuntimeManager:
    return runtime_manager


def _to_summary(sim: SimulationORM) -> SimulationSummaryResponse:
    state = sim.current_world_state or {}
    entities = state.get("entities") or {}
    return SimulationSummaryResponse(
        id=sim.id,
        title=sim.title,
        description=sim.description,
        status=sim.status,  # type: ignore[arg-type]
        current_turn=sim.current_turn,
        entity_count=len(entities),
        seed=sim.seed,
        created_at=sim.created_at,
        updated_at=sim.updated_at,
    )


def _to_detail(sim: SimulationORM) -> SimulationDetailResponse:
    return SimulationDetailResponse(
        id=sim.id,
        title=sim.title,
        description=sim.description,
        prompt=sim.prompt,
        status=sim.status,  # type: ignore[arg-type]
        current_turn=sim.current_turn,
        seed=sim.seed,
        settings=SimulationSettings.model_validate(sim.simulation_settings),
        specification=WorldSpecification.model_validate(sim.world_specification),
        world_state=WorldState.model_validate(sim.current_world_state),
        created_at=sim.created_at,
        updated_at=sim.updated_at,
    )


def get_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    return get_llm_provider(settings)


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings: Settings = Depends(get_settings),
    provider: LLMProvider = Depends(get_provider),
) -> HealthResponse:
    return HealthResponse(
        app=settings.app_name,
        version=settings.app_version,
        llm_provider=provider.provider_name,
        llm_configured=provider.is_configured,
    )


@router.post("/worlds/preview", response_model=WorldPreviewResponse)
async def preview_world(
    payload: WorldPreviewRequest,
    settings: Settings = Depends(get_settings),
    provider: LLMProvider = Depends(get_provider),
) -> WorldPreviewResponse:
    compiler = ScenarioCompilerService(llm=provider, settings=settings)
    try:
        return await compiler.compile_preview(payload.prompt)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/simulations", response_model=list[SimulationSummaryResponse])
def list_simulations(db: Session = Depends(get_db)) -> list[SimulationSummaryResponse]:
    repo = SimulationRepository(db)
    return [_to_summary(sim) for sim in repo.list_simulations()]


@router.delete("/simulations")
async def clear_all_simulations(
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> dict[str, int]:
    await runtime.shutdown()
    repo = SimulationRepository(db)
    deleted_count = repo.delete_all_simulations()
    return {"deleted_count": deleted_count}


@router.delete("/simulations/{simulation_id}")
async def delete_simulation(
    simulation_id: str,
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> dict[str, str | bool]:
    repo = SimulationRepository(db)
    if repo.get_simulation(simulation_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    if runtime.is_running(simulation_id):
        await runtime.pause(simulation_id, db)
    repo.delete_simulation(simulation_id)
    return {"deleted": True, "id": simulation_id}


@router.post("/simulations", response_model=SimulationDetailResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: CreateSimulationRequest,
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    repo = SimulationRepository(db)
    sim = repo.create_simulation(
        prompt=payload.prompt,
        specification=payload.specification,
        settings=payload.settings,
        seed=payload.seed,
    )
    return _to_detail(sim)


@router.get("/simulations/{simulation_id}", response_model=SimulationDetailResponse)
def get_simulation(simulation_id: str, db: Session = Depends(get_db)) -> SimulationDetailResponse:
    repo = SimulationRepository(db)
    sim = repo.get_simulation(simulation_id)
    if sim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    return _to_detail(sim)


@router.get("/simulations/{simulation_id}/events", response_model=list[SimulationEventResponse])
def get_simulation_events(simulation_id: str, db: Session = Depends(get_db)) -> list[SimulationEventResponse]:
    repo = SimulationRepository(db)
    if repo.get_simulation(simulation_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    events = repo.list_events(simulation_id)
    return [
        SimulationEventResponse(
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
        )
        for ev in events
    ]


@router.get("/simulations/{simulation_id}/entities", response_model=list[EntityModel])
def get_simulation_entities(simulation_id: str, db: Session = Depends(get_db)) -> list[EntityModel]:
    repo = SimulationRepository(db)
    sim = repo.get_simulation(simulation_id)
    if sim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    state = WorldState.model_validate(sim.current_world_state)
    return list(state.entities.values())


@router.get("/simulations/{simulation_id}/snapshots", response_model=list[WorldSnapshotResponse])
def get_simulation_snapshots(
    simulation_id: str, db: Session = Depends(get_db)
) -> list[WorldSnapshotResponse]:
    repo = SimulationRepository(db)
    if repo.get_simulation(simulation_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    snaps = repo.list_snapshots(simulation_id)
    return [
        WorldSnapshotResponse(
            id=s.id,
            simulation_id=s.simulation_id,
            turn_number=s.turn_number,
            world_state=WorldState.model_validate(s.world_state),
            created_at=s.created_at,
        )
        for s in snaps
    ]


@router.patch("/simulations/{simulation_id}/settings", response_model=SimulationDetailResponse)
def update_simulation_settings(
    simulation_id: str,
    payload: SimulationSettings,
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    repo = SimulationRepository(db)
    sim = repo.get_simulation(simulation_id)
    if sim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    sim.simulation_settings = payload.model_dump(mode="json")
    db.add(sim)
    db.commit()
    db.refresh(sim)
    return _to_detail(sim)


@router.post("/simulations/{simulation_id}/start", response_model=SimulationDetailResponse)
async def start_simulation(
    simulation_id: str,
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> SimulationDetailResponse:
    try:
        await runtime.start(simulation_id, db)
    except ValueError as exc:
        code = status.HTTP_404_NOT_FOUND if "not found" in str(exc).lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=str(exc)) from exc
    sim = SimulationRepository(db).get_simulation(simulation_id)
    assert sim is not None
    return _to_detail(sim)


@router.post("/simulations/{simulation_id}/pause", response_model=SimulationDetailResponse)
async def pause_simulation(
    simulation_id: str,
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> SimulationDetailResponse:
    try:
        await runtime.pause(simulation_id, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    sim = SimulationRepository(db).get_simulation(simulation_id)
    assert sim is not None
    return _to_detail(sim)


@router.post("/simulations/{simulation_id}/resume", response_model=SimulationDetailResponse)
async def resume_simulation(
    simulation_id: str,
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> SimulationDetailResponse:
    return await start_simulation(simulation_id=simulation_id, db=db, runtime=runtime)


@router.post("/simulations/{simulation_id}/step", response_model=SimulationDetailResponse)
async def step_simulation(
    simulation_id: str,
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> SimulationDetailResponse:
    repo = SimulationRepository(db)
    sim = repo.get_simulation(simulation_id)
    if sim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    if sim.status in ("completed", "stopped"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot step a simulation with status '{sim.status}'.",
        )
    try:
        await runtime.step_once(simulation_id, db=db)
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    sim_after = repo.get_simulation(simulation_id)
    assert sim_after is not None
    if sim_after.status == "ready":
        repo.update_status(sim_after, "paused")
    return _to_detail(sim_after)


@router.post("/simulations/{simulation_id}/stop", response_model=SimulationDetailResponse)
async def stop_simulation(
    simulation_id: str,
    db: Session = Depends(get_db),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> SimulationDetailResponse:
    try:
        await runtime.stop(simulation_id, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    sim = SimulationRepository(db).get_simulation(simulation_id)
    assert sim is not None
    return _to_detail(sim)


@router.post(
    "/simulations/{simulation_id}/interventions/preview",
    response_model=InterventionPreviewResponse,
)
async def preview_intervention(
    simulation_id: str,
    payload: InterventionPreviewRequest,
    db: Session = Depends(get_db),
    provider: LLMProvider = Depends(get_provider),
) -> InterventionPreviewResponse:
    repo = SimulationRepository(db)
    sim = repo.get_simulation(simulation_id)
    if sim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")
    state = WorldState.model_validate(sim.current_world_state)
    service = InterventionInterpreterService(llm=provider)
    try:
        return await service.preview(state, payload.instruction)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/simulations/{simulation_id}/interventions/apply",
    response_model=SimulationDetailResponse,
)
async def apply_intervention(
    simulation_id: str,
    payload: InterventionApplyRequest,
    db: Session = Depends(get_db),
    provider: LLMProvider = Depends(get_provider),
    runtime: SimulationRuntimeManager = Depends(get_runtime),
) -> SimulationDetailResponse:
    service = InterventionInterpreterService(llm=provider)
    lock = runtime.get_lock(simulation_id)
    async with lock:
        try:
            updated_state, ev = service.apply(db, simulation_id, payload)
        except ValueError as exc:
            code = (
                status.HTTP_404_NOT_FOUND
                if "not found" in str(exc).lower()
                else status.HTTP_422_UNPROCESSABLE_ENTITY
            )
            raise HTTPException(status_code=code, detail=str(exc)) from exc

        await runtime.broadcast(
            simulation_id,
            {
                "type": "turn_completed",
                "turn_number": updated_state.turn,
                "world_state": updated_state.model_dump(mode="json"),
                "events": [_serialize_event(ev)],
            },
        )
    sim = SimulationRepository(db).get_simulation(simulation_id)
    assert sim is not None
    return _to_detail(sim)


@router.get("/simulations/{simulation_id}/results", response_model=AftermathReport)
async def get_simulation_results(
    simulation_id: str,
    db: Session = Depends(get_db),
    provider: LLMProvider = Depends(get_provider),
) -> AftermathReport:
    service = OutcomeSummariserService(llm=provider)
    try:
        return await service.get_or_generate_report(db, simulation_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/simulations/{simulation_id}/export")
async def export_simulation(
    simulation_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|json)$"),
    db: Session = Depends(get_db),
    provider: LLMProvider = Depends(get_provider),
):
    repo = SimulationRepository(db)
    sim = repo.get_simulation(simulation_id)
    if sim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found.")

    summariser = OutcomeSummariserService(llm=provider)
    report = await summariser.get_or_generate_report(db, simulation_id)
    events = [_serialize_event(e) for e in repo.list_events(simulation_id)]

    if format == "json":
        return {
            "simulation": _to_detail(sim).model_dump(mode="json"),
            "aftermath": report.model_dump(mode="json"),
            "events": events,
        }

    md = summariser.render_markdown(report, events)
    return PlainTextResponse(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="worldsim-{simulation_id[:8]}.md"'},
    )


@ws_router.websocket("/ws/simulations/{simulation_id}")
async def simulation_websocket(websocket: WebSocket, simulation_id: str) -> None:
    await runtime_manager.connect_ws(simulation_id, websocket)
    try:
        while True:
            # Keep connection alive; accept optional ping messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        runtime_manager.disconnect_ws(simulation_id, websocket)
    except Exception:
        runtime_manager.disconnect_ws(simulation_id, websocket)
