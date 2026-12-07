"""Core 8-Step WorldSim Turn Execution Engine."""

from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.repository import SimulationRepository
from app.models.orm import SimulationEventORM, SimulationORM
from app.schemas.actions import ActionProposal, ActionResolution
from app.schemas.world import WorldState
from app.services.agents.decision_service import AgentDecisionService
from app.services.agents.manager import AgentManager
from app.services.llm.base import LLMProvider
from app.services.narration.narrator import WorldNarratorService
from app.services.simulation.adjudicator import ActionAdjudicationService
from app.services.simulation.engine.state_manager import StateManager
from app.services.simulation.mechanics.registry import ResolverRegistry
from app.services.simulation.rules.validator import WorldRulesValidator


@dataclass
class TurnExecutionResult:
    simulation_id: str
    turn_number: int
    world_state: WorldState
    events: list[SimulationEventORM]


class SimulationEngine:
    """Executes one complete, authoritative 8-step simulation turn."""

    def __init__(
        self,
        llm: LLMProvider,
        *,
        agent_manager: AgentManager | None = None,
        decision_service: AgentDecisionService | None = None,
        validator: WorldRulesValidator | None = None,
        resolver_registry: ResolverRegistry | None = None,
        adjudicator: ActionAdjudicationService | None = None,
        state_manager: StateManager | None = None,
        narrator: WorldNarratorService | None = None,
    ) -> None:
        self._agent_manager = agent_manager or AgentManager()
        self._decision_service = decision_service or AgentDecisionService(llm, self._agent_manager)
        self._validator = validator or WorldRulesValidator()
        self._resolver_registry = resolver_registry or ResolverRegistry()
        self._adjudicator = adjudicator or ActionAdjudicationService(llm)
        self._state_manager = state_manager or StateManager(self._validator)
        self._narrator = narrator or WorldNarratorService(llm)

    async def execute_turn(
        self,
        db: Session,
        simulation_id: str,
        *,
        override_proposals: list[ActionProposal] | None = None,
    ) -> TurnExecutionResult:
        repo = SimulationRepository(db)
        sim: SimulationORM | None = repo.get_simulation(simulation_id)
        if sim is None:
            raise ValueError(f"Simulation '{simulation_id}' not found.")

        # Step 1: Read World State
        state = WorldState.model_validate(sim.current_world_state)
        next_turn = state.turn + 1
        rng = random.Random(sim.seed + next_turn * 9973)

        previous_events = repo.list_events(simulation_id)
        last_event_id = previous_events[-1].id if previous_events else None

        # Step 2: Generate Agent Decisions IN PARALLEL (or use explicitly supplied proposals in tests)
        active_agents = self._agent_manager.get_active_autonomous_entities(state)
        proposals: list[ActionProposal] = []
        if override_proposals is not None:
            proposals = list(override_proposals)
        elif active_agents:
            raw_proposals = await asyncio.gather(
                *(self._decision_service.propose_action(state, entity) for entity in active_agents)
            )
            for proposal in raw_proposals:
                if proposal.related_event_id is None and last_event_id is not None:
                    proposal = proposal.model_copy(update={"related_event_id": last_event_id})
                proposals.append(proposal)

        created_events: list[SimulationEventORM] = []
        turn_summaries: list[str] = []
        resolved_entries: list[tuple[int, ActionProposal, ActionResolution]] = []

        for seq_idx, proposal in enumerate(proposals, start=1):
            # Step 3: Validate Actions deterministically
            validation = self._validator.validate_action(state, proposal)

            if not validation.is_valid:
                resolution = ActionResolution(
                    action=proposal,
                    outcome="invalid",
                    factors=[validation.reason or "Action violated world rules."],
                    applied_effects=[],
                    rejected_reason=validation.reason,
                    resolver_used="rules_validator",
                    summary=f"Action rejected: {validation.reason}",
                )
            else:
                # Step 4: Resolve Actions (deterministic resolver first, AI adjudication fallback)
                resolved = self._resolver_registry.resolve_if_applicable(state, proposal, rng)
                if resolved is None:
                    resolved = await self._adjudicator.adjudicate(state, proposal)

                # Step 5: Apply Consequences strictly via StateManager
                committed_effects = self._state_manager.apply_effects(state, resolved.applied_effects)
                resolution = resolved.model_copy(update={"applied_effects": committed_effects})

            # Step 6: Update Memory & Causal Links
            actor = state.entities.get(proposal.actor_id)
            if actor is not None:
                actor.activity_state = proposal.action_type
                self._agent_manager.record_memory(
                    actor,
                    turn=next_turn,
                    summary=f"Attempted '{proposal.action_description}' -> {resolution.outcome}. {resolution.summary}",
                    importance="high" if resolution.outcome in ("success", "invalid") else "medium",
                )
            for tid in proposal.target_ids:
                target_ent = state.entities.get(tid)
                if target_ent is not None and resolution.outcome != "invalid":
                    self._agent_manager.record_memory(
                        target_ent,
                        turn=next_turn,
                        summary=f"Experienced {proposal.action_type} from {actor.name if actor else proposal.actor_id}: {resolution.summary}",
                        importance="high",
                    )

            resolved_entries.append((seq_idx, proposal, resolution))

        # Step 7: Generate Narration IN PARALLEL (read-only — CANNOT mutate WorldState)
        entity_names = self._narrator.snapshot_entity_names(state)
        narrations = await asyncio.gather(
            *(
                self._narrator.narrate_event(
                    turn_number=next_turn,
                    setting=state.setting,
                    entity_names=entity_names,
                    resolution=resolution,
                )
                for _, _, resolution in resolved_entries
            )
        )

        for (seq_idx, proposal, resolution), narration in zip(resolved_entries, narrations):
            involved = list(dict.fromkeys([proposal.actor_id, *proposal.target_ids]))
            related = [proposal.related_event_id] if proposal.related_event_id else []

            ev = repo.add_event(
                simulation_id=simulation_id,
                turn_number=next_turn,
                sequence_number=seq_idx,
                event_type=narration.event_type,
                title=narration.title,
                narration=narration.narration,
                involved_entities=involved,
                action_data={
                    "actor_id": proposal.actor_id,
                    "action_type": proposal.action_type,
                    "action_description": proposal.action_description,
                    "ability_name": proposal.ability_name,
                    "intent": proposal.intent,
                    "factors": resolution.factors,
                    "resolver_used": resolution.resolver_used,
                    "rejected_reason": resolution.rejected_reason,
                },
                outcome=resolution.outcome,
                applied_effects=[e.model_dump(mode="json") for e in resolution.applied_effects],
                related_events=related,
            )
            created_events.append(ev)
            last_event_id = ev.id
            turn_summaries.append(f"Turn {next_turn}: {narration.title} ({resolution.outcome})")

        # Advance turn counter and refresh rolling summaries
        state.turn = next_turn
        state.recent_event_summaries = (state.recent_event_summaries + turn_summaries)[-8:]

        # Check natural climax / completion conditions so simulations reach a real verdict
        max_turns = int((sim.simulation_settings or {}).get("max_turns", 6))
        active_left = [e for e in state.entities.values() if e.status == "active"]
        decisive_leader = any(e.momentum >= 95.0 for e in active_left)
        reached_end = (
            next_turn >= max_turns
            or (len(state.entities) >= 2 and len(active_left) <= 1)
            or decisive_leader
        )
        next_status = "completed" if reached_end else None

        # Step 8: Persist updated WorldState & WorldSnapshot
        repo.update_simulation_state(
            sim,
            world_state=state,
            status=next_status,
            current_turn=next_turn,
        )
        repo.add_snapshot(simulation_id=simulation_id, turn_number=next_turn, world_state=state)

        return TurnExecutionResult(
            simulation_id=simulation_id,
            turn_number=next_turn,
            world_state=state,
            events=created_events,
        )
