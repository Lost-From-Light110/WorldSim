"""Outcome Summariser Service — generates concise, grounded Aftermath verdicts & exports."""

from __future__ import annotations

import json

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.repository import SimulationRepository
from app.schemas.simulation import AftermathReport
from app.schemas.world import WorldSpecification, WorldState
from app.services.llm.base import LLMProvider

SUMMARISER_SYSTEM_PROMPT = """You are the WorldSim Outcome Summariser.
Produce a SHORT, decisive, grounded Aftermath verdict based strictly on the recorded simulation history.

Rules:
1. Declare a clear `winner` (entity/faction name, or "Draw / Mutual Collapse" if truly tied).
2. Keep `overall_outcome` to 2–3 punchy sentences max — direct, concrete, and conclusive.
3. Keep each bullet in `turning_points`, `major_decisions`, `critical_events`, `world_changes` to 1 short line.
4. Ground every claim strictly in the recorded events and final WorldState.
5. Return strictly valid JSON matching SummaryOutput.
"""


class SummaryOutput(BaseModel):
    winner: str = Field(..., min_length=1, max_length=120)
    overall_outcome: str = Field(..., min_length=10, max_length=600)
    entity_outcomes: list[dict[str, str]] = Field(default_factory=list)
    turning_points: list[str] = Field(default_factory=list)
    major_decisions: list[str] = Field(default_factory=list)
    critical_events: list[str] = Field(default_factory=list)
    remaining_conflicts: list[str] = Field(default_factory=list)
    unresolved_objectives: list[str] = Field(default_factory=list)
    world_changes: list[str] = Field(default_factory=list)


class OutcomeSummariserService:
    """Produces and caches grounded Aftermath reports and Markdown/JSON exports."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def get_or_generate_report(
        self, db: Session, simulation_id: str, *, force_refresh: bool = False
    ) -> AftermathReport:
        repo = SimulationRepository(db)
        sim = repo.get_simulation(simulation_id)
        if sim is None:
            raise ValueError("Simulation not found.")

        if sim.aftermath_report and not force_refresh and sim.status in ("completed", "stopped"):
            return AftermathReport.model_validate(sim.aftermath_report)

        state = WorldState.model_validate(sim.current_world_state)
        spec = WorldSpecification.model_validate(sim.world_specification)
        events = repo.list_events(simulation_id)

        payload = {
            "title": sim.title,
            "total_turns": sim.current_turn,
            "status": sim.status,
            "entities": [
                {
                    "id": e.id,
                    "name": e.name,
                    "status": e.status,
                    "momentum": e.momentum,
                    "resources": {k: v.amount for k, v in e.resources.items()},
                    "goals": e.goals,
                }
                for e in state.entities.values()
            ],
            "environmental_conditions": state.environmental_conditions,
            "events": [
                {
                    "turn": ev.turn_number,
                    "type": ev.event_type,
                    "title": ev.title,
                    "outcome": ev.outcome,
                    "narration": ev.narration,
                }
                for ev in events[-30:]
            ],
        }

        summary = await self._llm.generate_structured(
            system_instruction=SUMMARISER_SYSTEM_PROMPT,
            prompt=(
                "Generate the concise final Aftermath verdict for this simulation:\n\n"
                f"{json.dumps(payload, indent=2)}"
            ),
            response_model=SummaryOutput,
            task_name="outcome_summariser",
            context=payload,
        )

        report = AftermathReport(
            simulation_id=sim.id,
            title=sim.title,
            total_turns=sim.current_turn,
            winner=summary.winner,
            overall_outcome=summary.overall_outcome,
            entity_outcomes=summary.entity_outcomes,
            turning_points=summary.turning_points,
            major_decisions=summary.major_decisions,
            critical_events=summary.critical_events,
            remaining_conflicts=summary.remaining_conflicts,
            unresolved_objectives=summary.unresolved_objectives,
            world_changes=summary.world_changes,
            is_real_world_hypothetical=spec.is_real_world_hypothetical,
        )

        if sim.status in ("completed", "stopped"):
            repo.save_aftermath(sim, report.model_dump(mode="json"))

        return report

    @staticmethod
    def render_markdown(report: AftermathReport, events: list[dict]) -> str:
        lines = [
            f"# {report.title} — Aftermath Verdict",
            "",
            f"**Winner / Leading Outcome:** {report.winner}",
            f"**Turns Simulated:** {report.total_turns}",
            "",
            "## Verdict",
            report.overall_outcome,
            "",
        ]
        if report.is_real_world_hypothetical:
            lines += [
                "> *Note: This is a hypothetical AI simulation, not a factual prediction.*",
                "",
            ]
        if report.entity_outcomes:
            lines.append("## Entity Outcomes")
            for eo in report.entity_outcomes:
                lines.append(f"- **{eo.get('name', 'Entity')}** ({eo.get('status', '')}): {eo.get('summary', '')}")
            lines.append("")
        if report.turning_points:
            lines.append("## Key Turning Points")
            lines.extend(f"- {tp}" for tp in report.turning_points)
            lines.append("")
        if report.world_changes:
            lines.append("## World Changes")
            lines.extend(f"- {wc}" for wc in report.world_changes)
            lines.append("")
        lines.append("## Event Log")
        for ev in events:
            lines.append(f"- **Turn {ev['turn_number']} — {ev['title']}** ({ev['outcome']}): {ev['narration']}")
        return "\n".join(lines) + "\n"
