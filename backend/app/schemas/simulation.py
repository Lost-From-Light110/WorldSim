"""API request/response schemas for simulations, events, interventions, and results."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.actions import EffectModel
from app.schemas.world import EntityModel, WorldRuleModel, WorldSpecification, WorldState

SimulationStatus = Literal["draft", "ready", "running", "paused", "completed", "stopped", "error"]
EventCategory = Literal[
    "action",
    "combat",
    "decision",
    "discovery",
    "diplomacy",
    "intervention",
    "consequence",
    "world",
]


class WorldPreviewRequest(BaseModel):
    prompt: str = Field(..., min_length=5, max_length=4000)


class WorldPreviewResponse(BaseModel):
    prompt: str
    specification: WorldSpecification
    provider_used: str


class SimulationSettings(BaseModel):
    speed_seconds: float = Field(default=2.0, ge=0.5, le=30.0)
    max_turns: int = Field(default=6, ge=1, le=50)


class CreateSimulationRequest(BaseModel):
    prompt: str = Field(..., min_length=5, max_length=4000)
    specification: WorldSpecification
    settings: SimulationSettings = Field(default_factory=SimulationSettings)
    seed: int | None = None


class SimulationSummaryResponse(BaseModel):
    id: str
    title: str
    description: str
    status: SimulationStatus
    current_turn: int
    entity_count: int
    seed: int
    created_at: datetime
    updated_at: datetime


class SimulationDetailResponse(BaseModel):
    id: str
    title: str
    description: str
    prompt: str
    status: SimulationStatus
    current_turn: int
    seed: int
    settings: SimulationSettings
    specification: WorldSpecification
    world_state: WorldState
    created_at: datetime
    updated_at: datetime


class SimulationEventResponse(BaseModel):
    id: str
    simulation_id: str
    turn_number: int
    sequence_number: int
    event_type: EventCategory
    title: str
    narration: str
    involved_entities: list[str]
    action_data: dict[str, Any]
    outcome: str
    applied_effects: list[dict[str, Any]]
    related_events: list[str]
    created_at: datetime


class WorldSnapshotResponse(BaseModel):
    id: str
    simulation_id: str
    turn_number: int
    world_state: WorldState
    created_at: datetime


class InterventionPreviewRequest(BaseModel):
    instruction: str = Field(..., min_length=3, max_length=1500)


class InterventionPreviewResponse(BaseModel):
    instruction: str
    summary: str
    effects: list[EffectModel] = Field(default_factory=list)
    new_rules: list[WorldRuleModel] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    is_valid: bool = True


class InterventionApplyRequest(BaseModel):
    instruction: str = Field(..., min_length=3, max_length=1500)
    summary: str = Field(..., min_length=1, max_length=500)
    effects: list[EffectModel] = Field(default_factory=list)
    new_rules: list[WorldRuleModel] = Field(default_factory=list)


class AftermathReport(BaseModel):
    simulation_id: str
    title: str
    total_turns: int
    winner: str = "Undecided"
    overall_outcome: str
    entity_outcomes: list[dict[str, str]]
    turning_points: list[str]
    major_decisions: list[str]
    critical_events: list[str]
    remaining_conflicts: list[str]
    unresolved_objectives: list[str]
    world_changes: list[str]
    is_real_world_hypothetical: bool = False


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    app: str
    version: str
    llm_provider: str
    llm_configured: bool
