"""Structured AI Adjudication Service for open-ended actions."""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.actions import (
    ActionProposal,
    ActionResolution,
    EffectModel,
    ResolutionOutcome,
)
from app.schemas.world import AttributeValue, WorldState
from app.services.llm.base import LLMProvider

ADJUDICATION_SYSTEM_PROMPT = """You are the WorldSim Action Adjudication Service.
Adjudicate an open-ended action proposed by an autonomous entity using the current WorldState.

Rules:
1. Choose one explicit outcome: success, partial_success, failure, or interrupted.
2. Provide 1–2 concise `factors` explaining why that outcome occurred.
3. Propose ONLY supported `applied_effects` grounded in the scenario's own state:
   resources (capital, supplies, energy), domain attributes, relationships, status, or world conditions.
   Only update optional `key="momentum"` as a secondary summary indicator when the turn meaningfully
   shifts overall standing.
4. Respect resource floors (never spend more than an entity has) and never reactivate eliminated entities.
5. Keep `summary` to 1–2 punchy sentences (under 35 words).
6. Return strictly valid JSON matching AdjudicationOutput.
"""


class LeanEffectModel(BaseModel):
    """Flat effect schema for fast adjudication (no nested EntityModel tree)."""

    effect_type: Literal[
        "modify_attribute",
        "set_attribute",
        "consume_resource",
        "change_status",
        "add_status_effect",
        "remove_status_effect",
        "change_relationship",
        "modify_world_condition",
        "add_known_information",
    ]
    target_entity_id: str | None = None
    secondary_entity_id: str | None = None
    key: str | None = None
    numeric_delta: float | None = None
    value: AttributeValue | None = None
    stance: Literal["allied", "friendly", "neutral", "suspicious", "hostile", "rival"] | None = None
    notes: str = Field(default="", max_length=200)


class AdjudicationOutput(BaseModel):
    outcome: ResolutionOutcome = "partial_success"
    factors: list[str] = Field(default_factory=list)
    applied_effects: list[LeanEffectModel] = Field(default_factory=list)
    summary: str = Field(default="", max_length=400)


class ActionAdjudicationService:
    """Uses structured LLM output to adjudicate actions that lack a deterministic resolver."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def adjudicate(self, state: WorldState, action: ActionProposal) -> ActionResolution:
        actor = state.entities[action.actor_id]
        targets = [
            {
                "id": state.entities[tid].id,
                "name": state.entities[tid].name,
                "status": state.entities[tid].status,
                "momentum": state.entities[tid].momentum,
                "resources": {k: v.amount for k, v in state.entities[tid].resources.items()},
            }
            for tid in action.target_ids
            if tid in state.entities
        ]
        payload = {
            "turn": state.turn + 1,
            "setting": state.setting,
            "environmental_conditions": state.environmental_conditions,
            "actor": {
                "id": actor.id,
                "name": actor.name,
                "momentum": actor.momentum,
                "resources": {k: v.amount for k, v in actor.resources.items()},
                "goals": actor.goals[:2],
            },
            "targets": targets,
            "action": {
                "actor_id": action.actor_id,
                "action_type": action.action_type,
                "action_description": action.action_description,
                "ability_name": action.ability_name,
                "target_ids": action.target_ids,
            },
        }
        result = await self._llm.generate_structured(
            system_instruction=ADJUDICATION_SYSTEM_PROMPT,
            prompt=(
                "Adjudicate the following action and return structured effects:\n\n"
                f"{json.dumps(payload)}"
            ),
            response_model=AdjudicationOutput,
            task_name="action_adjudication",
            context={"state": payload, "action": action.model_dump()},
        )
        effects = [EffectModel.model_validate(e.model_dump()) for e in result.applied_effects]
        return ActionResolution(
            action=action,
            outcome=result.outcome,
            factors=result.factors,
            applied_effects=effects,
            resolver_used=f"ai_adjudicator:{self._llm.provider_name}",
            summary=result.summary,
        )
