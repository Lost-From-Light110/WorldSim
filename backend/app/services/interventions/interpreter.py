"""User Intervention Interpreter — preview, validate, and apply mid-simulation twists."""

from __future__ import annotations

import json

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.repository import SimulationRepository
from app.models.orm import SimulationEventORM
from app.schemas.actions import EffectModel
from app.schemas.simulation import (
    InterventionApplyRequest,
    InterventionPreviewResponse,
)
from app.schemas.world import WorldRuleModel, WorldState
from app.services.llm.base import LLMProvider
from app.services.simulation.engine.state_manager import StateManager
from app.services.simulation.rules.validator import WorldRulesValidator

INTERVENTION_SYSTEM_PROMPT = """You are the WorldSim Intervention Interpreter.
Convert a user's mid-simulation twist or instruction into a structured InterventionPlan JSON object.

Rules:
1. Propose ONLY supported EffectModel mutations: create_entity, modify_attribute (including key="momentum"),
   set_attribute, consume_resource, transfer_resource, change_status, add_status_effect,
   remove_status_effect, move_entity, change_relationship, activate_entity, deactivate_entity,
   modify_world_condition, add_known_information.
2. You may also propose optional new declarative WorldRuleModel entries in `new_rules`.
3. Write a crisp 1-sentence `summary` of what will change.
4. Reference ONLY existing entity IDs (unless creating a new entity via `create_entity`).
5. Return strictly valid JSON matching InterventionPlan.
"""


class InterventionPlan(BaseModel):
    summary: str = Field(..., min_length=3, max_length=400)
    effects: list[EffectModel] = Field(default_factory=list)
    new_rules: list[WorldRuleModel] = Field(default_factory=list)


class InterventionInterpreterService:
    """Interprets, validates, and commits live user interventions safely."""

    def __init__(
        self,
        llm: LLMProvider,
        *,
        validator: WorldRulesValidator | None = None,
        state_manager: StateManager | None = None,
    ) -> None:
        self._llm = llm
        self._validator = validator or WorldRulesValidator()
        self._state_manager = state_manager or StateManager(self._validator)

    async def preview(
        self, state: WorldState, instruction: str
    ) -> InterventionPreviewResponse:
        cleaned = instruction.strip()
        if len(cleaned) < 3:
            raise ValueError("Intervention instruction must be at least 3 characters.")

        payload = {
            "turn": state.turn,
            "setting": state.setting,
            "entities": [
                {
                    "id": e.id,
                    "name": e.name,
                    "entity_type": e.entity_type,
                    "status": e.status,
                    "momentum": e.momentum,
                    "location": e.location,
                    "resources": list(e.resources.keys()),
                }
                for e in state.entities.values()
            ],
            "locations": list(state.locations.keys()),
            "environmental_conditions": state.environmental_conditions,
        }

        plan = await self._llm.generate_structured(
            system_instruction=INTERVENTION_SYSTEM_PROMPT,
            prompt=(
                f"User intervention instruction:\n\"{cleaned}\"\n\n"
                f"Current World State summary:\n{json.dumps(payload, indent=2)}"
            ),
            response_model=InterventionPlan,
            task_name="intervention_interpreter",
            context={"instruction": cleaned, "state": payload},
        )

        valid_effects: list[EffectModel] = []
        warnings: list[str] = []
        # Validate against a deep copy so preview never mutates state
        sim_copy = state.model_copy(deep=True)
        for eff in plan.effects:
            check = self._validator.validate_effect(sim_copy, eff)
            if check.is_valid:
                self._state_manager.apply_effects(sim_copy, [eff])
                valid_effects.append(eff)
            else:
                warnings.append(f"Skipped invalid effect ({eff.effect_type}): {check.reason}")

        return InterventionPreviewResponse(
            instruction=cleaned,
            summary=plan.summary,
            effects=valid_effects,
            new_rules=plan.new_rules,
            warnings=warnings,
            is_valid=len(valid_effects) > 0 or len(plan.new_rules) > 0,
        )

    def apply(
        self, db: Session, simulation_id: str, request: InterventionApplyRequest
    ) -> tuple[WorldState, SimulationEventORM]:
        repo = SimulationRepository(db)
        sim = repo.get_simulation(simulation_id)
        if sim is None:
            raise ValueError("Simulation not found.")

        state = WorldState.model_validate(sim.current_world_state)
        committed_effects = self._state_manager.apply_effects(state, request.effects)

        existing_rule_ids = {r.id for r in state.world_rules}
        added_rules: list[WorldRuleModel] = []
        for rule in request.new_rules:
            if rule.id not in existing_rule_ids:
                state.world_rules.append(rule)
                existing_rule_ids.add(rule.id)
                added_rules.append(rule)

        if not committed_effects and not added_rules:
            raise ValueError("No valid effects or rules to apply from this intervention.")

        # Record intervention in dedicated table
        repo.add_intervention(
            simulation_id=simulation_id,
            turn_number=state.turn,
            instruction=request.instruction,
            summary=request.summary,
            applied_effects=[e.model_dump(mode="json") for e in committed_effects],
            new_rules=[r.model_dump(mode="json") for r in added_rules],
        )

        # Record intervention as a first-class event in the chronological feed
        existing_events = repo.list_events(simulation_id)
        turn_events = [e for e in existing_events if e.turn_number == state.turn]
        next_seq = (max((e.sequence_number for e in turn_events), default=0)) + 1

        involved: list[str] = []
        for eff in committed_effects:
            if eff.target_entity_id and eff.target_entity_id not in involved:
                involved.append(eff.target_entity_id)
            if eff.new_entity and eff.new_entity.id not in involved:
                involved.append(eff.new_entity.id)

        ev = repo.add_event(
            simulation_id=simulation_id,
            turn_number=state.turn,
            sequence_number=next_seq,
            event_type="intervention",
            title=f"User Twist: {request.instruction[:60]}",
            narration=request.summary,
            involved_entities=involved,
            action_data={
                "type": "user_intervention",
                "instruction": request.instruction,
                "new_rules": [r.name for r in added_rules],
            },
            outcome="success",
            applied_effects=[e.model_dump(mode="json") for e in committed_effects],
            related_events=[existing_events[-1].id] if existing_events else [],
        )

        state.recent_event_summaries = (
            state.recent_event_summaries + [f"Turn {state.turn} Twist: {request.summary}"]
        )[-8:]

        # Persist updated world state
        repo.update_simulation_state(sim, world_state=state)
        return state, ev
