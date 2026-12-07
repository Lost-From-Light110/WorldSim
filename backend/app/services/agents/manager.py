"""Agent perception scoping and bounded memory management."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.schemas.world import EntityModel, MemoryEntry, WorldState


class AgentManager:
    """Manages active autonomous entities, scoped perception, and bounded memory."""

    def __init__(self, max_memory_items: int | None = None) -> None:
        self._max_memory = max_memory_items or get_settings().max_memory_items_per_agent

    def get_active_autonomous_entities(self, state: WorldState) -> list[EntityModel]:
        """Return all entities that are active and autonomous in deterministic ID order."""
        return [
            ent
            for ent in sorted(state.entities.values(), key=lambda e: e.id)
            if ent.status == "active" and ent.is_autonomous
        ]

    def build_scoped_perception(self, state: WorldState, entity: EntityModel) -> dict[str, Any]:
        """Construct a perception payload containing ONLY what this entity reasonably knows.

        Other entities' private memory, hidden known_information, and internal goals are NOT exposed.
        """
        visible_entities: list[dict[str, Any]] = []
        for other in state.entities.values():
            if other.id == entity.id:
                continue
            same_location = other.location == entity.location
            relationship = entity.relationships.get(other.id)
            # An entity can perceive co-located entities or entities it already has a relationship with
            if same_location or relationship is not None:
                visible_entities.append(
                    {
                        "id": other.id,
                        "name": other.name,
                        "entity_type": other.entity_type,
                        "status": other.status,
                        "location": other.location,
                        "same_location": same_location,
                        "observable_status_effects": list(other.status_effects),
                        "relationship_from_self": relationship.model_dump() if relationship else None,
                    }
                )

        current_loc = state.locations.get(entity.location)
        return {
            "turn": state.turn,
            "setting": state.setting,
            "environmental_conditions": dict(state.environmental_conditions),
            "current_location": current_loc.model_dump() if current_loc else {"id": entity.location},
            "self": {
                "id": entity.id,
                "name": entity.name,
                "entity_type": entity.entity_type,
                "description": entity.description,
                "personality": entity.personality,
                "goals": list(entity.goals),
                "abilities": [a.model_dump() for a in entity.abilities if a.available],
                "attributes": dict(entity.attributes),
                "resources": {k: v.model_dump() for k, v in entity.resources.items()},
                "status": entity.status,
                "status_effects": list(entity.status_effects),
                "known_information": list(entity.known_information[-10:]),
                "recent_memory": [m.model_dump() for m in entity.memory[-self._max_memory :]],
            },
            "visible_entities": visible_entities,
            "active_world_rules": [
                {"id": r.id, "name": r.name, "description": r.description, "rule_type": r.rule_type}
                for r in state.world_rules
                if r.active
            ],
            "recent_world_events": list(state.recent_event_summaries[-5:]),
        }

    def record_memory(
        self,
        entity: EntityModel,
        *,
        turn: int,
        summary: str,
        importance: str = "medium",
    ) -> None:
        """Append a concise memory entry while keeping memory bounded."""
        imp = importance if importance in ("low", "medium", "high") else "medium"
        entity.memory.append(
            MemoryEntry(turn=turn, summary=summary[:295], importance=imp)  # type: ignore[arg-type]
        )
        if len(entity.memory) > self._max_memory:
            # Keep high-importance memories where possible, otherwise drop oldest
            high = [m for m in entity.memory if m.importance == "high"]
            others = [m for m in entity.memory if m.importance != "high"]
            keep_others = max(0, self._max_memory - len(high[-4:]))
            merged = sorted(
                high[-4:] + others[-keep_others:] if keep_others > 0 else high[-self._max_memory :],
                key=lambda m: m.turn,
            )
            entity.memory = merged[-self._max_memory :]
