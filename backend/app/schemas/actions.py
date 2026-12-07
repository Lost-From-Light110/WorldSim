"""Schemas for generic actions, structured effects, and action resolutions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.world import AttributeValue, EntityModel

EffectType = Literal[
    "modify_attribute",
    "set_attribute",
    "consume_resource",
    "transfer_resource",
    "change_status",
    "add_status_effect",
    "remove_status_effect",
    "move_entity",
    "change_relationship",
    "create_entity",
    "activate_entity",
    "deactivate_entity",
    "modify_world_condition",
    "add_known_information",
]


class EffectModel(BaseModel):
    """A single validated state mutation applied exclusively by the engine."""

    effect_type: EffectType
    target_entity_id: str | None = None
    secondary_entity_id: str | None = None
    key: str | None = None
    numeric_delta: float | None = None
    value: AttributeValue | None = None
    stance: Literal["allied", "friendly", "neutral", "suspicious", "hostile", "rival"] | None = None
    notes: str = Field(default="", max_length=300)
    new_entity: EntityModel | None = None


class ActionProposal(BaseModel):
    """Generic action proposed by an autonomous agent."""

    actor_id: str = Field(..., min_length=1)
    action_description: str = Field(..., min_length=1, max_length=500)
    action_type: str = Field(default="general", max_length=80)
    target_ids: list[str] = Field(default_factory=list)
    intent: str = Field(default="", max_length=300)
    ability_name: str | None = None
    preconditions: list[str] = Field(default_factory=list)
    resource_costs: dict[str, float] = Field(default_factory=dict)
    proposed_effects: list[EffectModel] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high", "extreme"] = "medium"
    related_event_id: str | None = None


ResolutionOutcome = Literal["success", "partial_success", "failure", "interrupted", "invalid"]


class ActionResolution(BaseModel):
    """Authoritative outcome produced by the Simulation Engine."""

    action: ActionProposal
    outcome: ResolutionOutcome
    factors: list[str] = Field(default_factory=list)
    applied_effects: list[EffectModel] = Field(default_factory=list)
    rejected_reason: str | None = None
    resolver_used: str = "generic"
    summary: str = ""
