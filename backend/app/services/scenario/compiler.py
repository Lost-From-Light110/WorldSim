"""Scenario Compiler and World Generator service."""

from __future__ import annotations

import re

from app.core.config import Settings, get_settings
from app.schemas.simulation import WorldPreviewResponse
from app.schemas.world import LocationModel, WorldSpecification
from app.services.llm.base import LLMProvider

SCENARIO_COMPILER_SYSTEM_PROMPT = """You are the WorldSim Scenario Compiler and World Generator.
Convert any natural-language scenario description into a rich, self-consistent, domain-independent
WorldSpecification JSON object.

Rules:
1. Do NOT force scenarios into rigid templates. Infer whatever entity types, attributes, abilities,
   resources, locations, relationships, and world rules best fit the user's description.
2. Entities can be fictional characters, humans, animals, companies, kingdoms, governments,
   organisations, civilisations, or custom user-defined entities.
3. Give each entity distinct personality, concrete goals, bounded starting known_information
   (do NOT make agents omniscient), and scenario-appropriate numeric/descriptive attributes & resources.
4. Explicitly list any assumptions you inferred in the `assumptions` array so the user can inspect and edit them.
5. If the scenario depicts real-world economics, politics, or geopolitics, set `is_real_world_hypothetical` to true.
6. Return strictly valid JSON matching the WorldSpecification schema.
"""


def _normalize_id(raw: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", raw.lower()).strip("_")
    return slug[:60] or fallback


class ScenarioCompilerService:
    """Compiles a natural-language user prompt into a validated WorldSpecification."""

    def __init__(self, llm: LLMProvider, settings: Settings | None = None) -> None:
        self._llm = llm
        self._settings = settings or get_settings()

    async def compile_preview(self, prompt: str) -> WorldPreviewResponse:
        cleaned = prompt.strip()
        if len(cleaned) < 5:
            raise ValueError("Scenario prompt must be at least 5 characters long.")
        if len(cleaned) > self._settings.max_prompt_length:
            raise ValueError(
                f"Scenario prompt exceeds maximum length of {self._settings.max_prompt_length} characters."
            )

        spec = await self._llm.generate_structured(
            system_instruction=SCENARIO_COMPILER_SYSTEM_PROMPT,
            prompt=(
                "Compile the following user scenario into a structured WorldSpecification:\n\n"
                f"{cleaned}"
            ),
            response_model=WorldSpecification,
            task_name="scenario_compiler",
            context={"user_prompt": cleaned},
        )

        normalized = self._sanitize_specification(spec)
        return WorldPreviewResponse(
            prompt=cleaned,
            specification=normalized,
            provider_used=self._llm.provider_name,
        )

    def _sanitize_specification(self, spec: WorldSpecification) -> WorldSpecification:
        """Enforce entity caps, unique IDs, and valid location references."""
        capped_entities = spec.entities[: self._settings.max_entities_per_world]

        locations = list(spec.locations)
        if not locations:
            locations = [
                LocationModel(
                    id="central_area",
                    name="Central Area",
                    description=spec.setting[:300],
                )
            ]

        seen_loc_ids: set[str] = set()
        clean_locations: list[LocationModel] = []
        for idx, loc in enumerate(locations):
            loc_id = _normalize_id(loc.id or loc.name, f"location_{idx + 1}")
            while loc_id in seen_loc_ids:
                loc_id = f"{loc_id}_{idx + 1}"
            seen_loc_ids.add(loc_id)
            clean_locations.append(loc.model_copy(update={"id": loc_id}))

        default_loc = clean_locations[0].id
        seen_ent_ids: set[str] = set()
        clean_entities = []
        for idx, ent in enumerate(capped_entities):
            ent_id = _normalize_id(ent.id or ent.name, f"entity_{idx + 1}")
            while ent_id in seen_ent_ids:
                ent_id = f"{ent_id}_{idx + 1}"
            seen_ent_ids.add(ent_id)
            loc_ref = ent.location if ent.location in seen_loc_ids else default_loc
            clean_entities.append(ent.model_copy(update={"id": ent_id, "location": loc_ref}))

        return spec.model_copy(update={"entities": clean_entities, "locations": clean_locations})
