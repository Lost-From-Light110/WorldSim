"""Agent Decision Service — asks the LLM to propose one grounded action per active entity."""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.actions import ActionProposal
from app.schemas.world import EntityModel, WorldState
from app.services.agents.manager import AgentManager
from app.services.llm.base import LLMProvider

AGENT_DECISION_SYSTEM_PROMPT = """You are the WorldSim Agent Decision Service.
Given a single autonomous entity's scoped perception of the world, propose ONE crisp,
in-character action that advances the entity's goals.

Rules:
1. Only act on information present in the entity's scoped perception.
2. Respect available abilities, current resources, personality, and active world rules.
3. Keep `action_description` to 1 punchy sentence (under 25 words).
4. Set `target_ids` only to IDs present in `visible_entities` (or empty list).
5. Return strictly valid JSON matching LeanActionProposal.
"""


class LeanActionProposal(BaseModel):
    """Flat, fast JSON schema for LLM agent decisions (no deeply nested entity trees)."""

    actor_id: str = Field(..., min_length=1)
    action_description: str = Field(..., min_length=1, max_length=300)
    action_type: Literal["combat", "diplomacy", "survival", "strategy", "economy", "general"] = "strategy"
    target_ids: list[str] = Field(default_factory=list)
    intent: str = Field(default="", max_length=200)
    ability_name: str | None = None
    risk_level: Literal["low", "medium", "high", "extreme"] = "medium"


class AgentDecisionService:
    """Generates action proposals for individual autonomous entities."""

    def __init__(self, llm: LLMProvider, agent_manager: AgentManager | None = None) -> None:
        self._llm = llm
        self._agent_manager = agent_manager or AgentManager()

    async def propose_action(self, state: WorldState, entity: EntityModel) -> ActionProposal:
        perception = self._agent_manager.build_scoped_perception(state, entity)
        prompt = (
            f"Decide the next action for '{entity.name}' (id: {entity.id}) on Turn {state.turn + 1}.\n\n"
            f"Scoped Perception:\n{json.dumps(perception)}"
        )
        lean = await self._llm.generate_structured(
            system_instruction=AGENT_DECISION_SYSTEM_PROMPT,
            prompt=prompt,
            response_model=LeanActionProposal,
            task_name="agent_decision",
            context={"perception": perception, "entity_id": entity.id, "turn": state.turn + 1},
        )
        # Attach ability resource costs deterministically from authoritative EntityModel
        costs: dict[str, float] = {}
        if lean.ability_name:
            matched = next(
                (a for a in entity.abilities if a.name.lower() == lean.ability_name.lower()),
                None,
            )
            if matched:
                costs = dict(matched.cost)

        return ActionProposal(
            actor_id=entity.id,
            action_description=lean.action_description,
            action_type=lean.action_type,
            target_ids=[tid for tid in lean.target_ids if tid in state.entities],
            intent=lean.intent,
            ability_name=lean.ability_name,
            resource_costs=costs,
            risk_level=lean.risk_level,
        )
