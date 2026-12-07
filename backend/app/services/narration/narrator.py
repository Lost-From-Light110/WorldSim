"""World Narrator Service — turns committed engine outcomes into engaging prose."""

from __future__ import annotations

import json

from pydantic import BaseModel, Field

from app.schemas.actions import ActionResolution
from app.schemas.simulation import EventCategory
from app.schemas.world import WorldState
from app.services.llm.base import LLMProvider

NARRATOR_SYSTEM_PROMPT = """You are the WorldSim World Narrator.
Turn a COMMITTED simulation event into a PUNCHY, ultra-concise 1–2 sentence game beat (under 35 words).

Critical Rules:
1. Be SHORT, vivid, and direct — NEVER write long paragraphs or boring walls of text.
2. Narrate ONLY what actually happened in the committed resolution and applied effects.
3. NEVER invent new state changes, eliminations, or outcomes not in `applied_effects`.
4. Give a crisp, dramatic 3–6 word `title`.
5. Choose the best `event_type`: action, combat, decision, discovery, diplomacy, consequence, or world.
6. Return strictly valid JSON matching NarrationOutput.
"""


class NarrationOutput(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    event_type: EventCategory = "action"
    narration: str = Field(..., min_length=10, max_length=1600)


class WorldNarratorService:
    """Strictly read-only narrator grounded in committed simulation outcomes."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def narrate_event(
        self,
        *,
        turn_number: int,
        setting: str,
        entity_names: dict[str, str],
        resolution: ActionResolution,
    ) -> NarrationOutput:
        # Pass only read-only serialized context — never a mutable WorldState reference
        payload = {
            "turn_number": turn_number,
            "setting": setting,
            "actor_name": entity_names.get(resolution.action.actor_id, resolution.action.actor_id),
            "target_names": [entity_names.get(tid, tid) for tid in resolution.action.target_ids],
            "action_type": resolution.action.action_type,
            "action_description": resolution.action.action_description,
            "ability_name": resolution.action.ability_name,
            "outcome": resolution.outcome,
            "factors": resolution.factors,
            "summary": resolution.summary,
            "rejected_reason": resolution.rejected_reason,
            "applied_effects": [e.model_dump(mode="json") for e in resolution.applied_effects],
        }
        return await self._llm.generate_structured(
            system_instruction=NARRATOR_SYSTEM_PROMPT,
            prompt=(
                "Write a vivid, grounded event report for this committed simulation event:\n\n"
                f"{json.dumps(payload, indent=2)}"
            ),
            response_model=NarrationOutput,
            task_name="world_narrator",
            context=payload,
        )

    @staticmethod
    def snapshot_entity_names(state: WorldState) -> dict[str, str]:
        return {eid: ent.name for eid, ent in state.entities.items()}
