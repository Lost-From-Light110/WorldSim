"""Extensible optional specialised mechanic resolvers (Combat & Resource/Survival)."""

from __future__ import annotations

import random
from abc import ABC, abstractmethod

from app.schemas.actions import ActionProposal, ActionResolution, EffectModel
from app.schemas.world import EntityModel, WorldState


def _numeric_attr(entity: EntityModel, keys: tuple[str, ...], default: float = 50.0) -> float:
    for k in keys:
        val = entity.attributes.get(k)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
    return default


def _ability_cost_effects(actor: EntityModel, action: ActionProposal) -> list[EffectModel]:
    costs: dict[str, float] = {k: float(v) for k, v in action.resource_costs.items() if v > 0}
    if action.ability_name:
        matched = next(
            (a for a in actor.abilities if a.name.lower() == action.ability_name.lower()), None
        )
        if matched:
            for k, v in matched.cost.items():
                if v > 0:
                    costs[k] = max(costs.get(k, 0.0), float(v))

    effects: list[EffectModel] = []
    for res_key, cost in costs.items():
        if res_key in actor.resources:
            effects.append(
                EffectModel(
                    effect_type="consume_resource",
                    target_entity_id=actor.id,
                    key=res_key,
                    numeric_delta=-round(cost, 2),
                    notes=f"Cost of {action.ability_name or action.action_type}",
                )
            )
    return effects


class MechanicResolver(ABC):
    """Base interface for optional domain-specific deterministic resolvers."""

    name: str = "base"

    @abstractmethod
    def can_handle(self, state: WorldState, action: ActionProposal) -> bool:
        """Return True if this resolver should deterministically adjudicate the action."""

    @abstractmethod
    def resolve(
        self, state: WorldState, action: ActionProposal, rng: random.Random
    ) -> ActionResolution:
        """Deterministically resolve the action and return an ActionResolution."""


class CombatResolver(MechanicResolver):
    """Lightweight deterministic resolver for combat/conflict interactions."""

    name = "combat_resolver"
    COMBAT_TYPES = {"combat", "attack", "strike", "clash", "assault", "counterattack", "defend"}

    def can_handle(self, state: WorldState, action: ActionProposal) -> bool:
        return action.action_type.lower() in self.COMBAT_TYPES and len(action.target_ids) >= 1

    def resolve(
        self, state: WorldState, action: ActionProposal, rng: random.Random
    ) -> ActionResolution:
        actor = state.entities[action.actor_id]
        target = state.entities[action.target_ids[0]]

        atk = (
            _numeric_attr(actor, ("strength", "military_strength", "attack", "power"), 60.0) * 0.55
            + _numeric_attr(actor, ("speed", "combat_iq", "readiness"), 60.0) * 0.45
        )
        defense = (
            _numeric_attr(target, ("durability", "military_strength", "resilience", "health"), 60.0) * 0.55
            + _numeric_attr(target, ("speed", "perception", "composure"), 60.0) * 0.45
        )
        roll = rng.uniform(-12.0, 12.0)
        margin = (atk - defense) + roll

        effects: list[EffectModel] = _ability_cost_effects(actor, action)
        factors = [
            f"{actor.name} offensive rating {atk:.1f} vs {target.name} defensive rating {defense:.1f}",
            f"Tactical variance {roll:+.1f} (net margin {margin:+.1f})",
        ]

        if margin >= 8.0:
            outcome = "success"
            impact = round(min(26.0, max(12.0, 14.0 + margin * 0.4)), 1)
            summary = f"{actor.name}'s {action.ability_name or 'attack'} overwhelms {target.name}."
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=actor.id,
                    key="momentum",
                    numeric_delta=round(impact * 0.65, 1),
                    notes="Dominant exchange",
                )
            )
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=target.id,
                    key="momentum",
                    numeric_delta=-round(impact * 0.85, 1),
                    notes="Lost ground",
                )
            )
        elif margin >= -6.0:
            outcome = "partial_success"
            impact = round(min(15.0, max(6.0, 8.0 + margin * 0.25)), 1)
            summary = f"{actor.name} lands pressure on {target.name}, but {target.name} holds ground."
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=actor.id,
                    key="momentum",
                    numeric_delta=round(impact * 0.4, 1),
                    notes="Slight edge",
                )
            )
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=target.id,
                    key="momentum",
                    numeric_delta=-round(impact * 0.45, 1),
                    notes="Absorbed impact",
                )
            )
        else:
            outcome = "failure"
            impact = 0.0
            summary = f"{target.name} counters {actor.name}'s move and flips the momentum."
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=target.id,
                    key="momentum",
                    numeric_delta=10.0,
                    notes="Clean counter",
                )
            )
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=actor.id,
                    key="momentum",
                    numeric_delta=-8.0,
                    notes="Move countered",
                )
            )

        if impact > 0:
            # Prefer reducing a stamina/health/manpower/durability track that already exists on target
            if "stamina" in target.resources:
                cur = target.resources["stamina"]
                actual_loss = min(impact, max(0.0, cur.amount - cur.min_value))
                if actual_loss > 0:
                    effects.append(
                        EffectModel(
                            effect_type="consume_resource",
                            target_entity_id=target.id,
                            key="stamina",
                            numeric_delta=-round(actual_loss, 1),
                            notes="Combat impact",
                        )
                    )
            elif "manpower" in target.resources:
                cur = target.resources["manpower"]
                loss = min(round(impact * 45, 0), max(0.0, cur.amount - cur.min_value))
                if loss > 0:
                    effects.append(
                        EffectModel(
                            effect_type="consume_resource",
                            target_entity_id=target.id,
                            key="manpower",
                            numeric_delta=-loss,
                            notes="Battle casualties",
                        )
                    )
            elif "health" in target.attributes and isinstance(target.attributes["health"], (int, float)):
                effects.append(
                    EffectModel(
                        effect_type="modify_attribute",
                        target_entity_id=target.id,
                        key="health",
                        numeric_delta=-impact,
                        notes="Combat damage",
                    )
                )
            elif "durability" in target.attributes and isinstance(target.attributes["durability"], (int, float)):
                effects.append(
                    EffectModel(
                        effect_type="modify_attribute",
                        target_entity_id=target.id,
                        key="durability",
                        numeric_delta=-round(impact * 0.5, 1),
                        notes="Wear from sustained impact",
                    )
                )

            if outcome == "success":
                effects.append(
                    EffectModel(
                        effect_type="add_status_effect",
                        target_entity_id=target.id,
                        value="pressured",
                        notes="Forced onto the defensive",
                    )
                )

        # Relationship shifts reflect combat hostility
        effects.append(
            EffectModel(
                effect_type="change_relationship",
                target_entity_id=target.id,
                secondary_entity_id=actor.id,
                stance="hostile",
                numeric_delta=-12.0 if outcome != "failure" else -6.0,
                notes=f"Engaged in combat by {actor.name}",
            )
        )

        # Target learns about the ability used
        if action.ability_name:
            effects.append(
                EffectModel(
                    effect_type="add_known_information",
                    target_entity_id=target.id,
                    value=f"Observed {actor.name} using {action.ability_name}.",
                )
            )

        return ActionResolution(
            action=action,
            outcome=outcome,  # type: ignore[arg-type]
            factors=factors,
            applied_effects=effects,
            resolver_used=self.name,
            summary=summary,
        )


class ResourceSurvivalResolver(MechanicResolver):
    """Lightweight deterministic resolver for survival, repair, rationing, and economic actions."""

    name = "resource_survival_resolver"
    SURVIVAL_TYPES = {"survival", "repair", "gather", "ration", "produce", "economy", "salvage", "triage"}

    def can_handle(self, state: WorldState, action: ActionProposal) -> bool:
        return action.action_type.lower() in self.SURVIVAL_TYPES

    def resolve(
        self, state: WorldState, action: ActionProposal, rng: random.Random
    ) -> ActionResolution:
        actor = state.entities[action.actor_id]
        skill = _numeric_attr(
            actor, ("engineering", "science", "survival", "leadership", "influence"), 65.0
        )

        # Account for harsh environmental conditions (e.g. Mars dust storm)
        hazard = 0.0
        storm = state.environmental_conditions.get("dust_storm_intensity")
        if isinstance(storm, (int, float)):
            hazard += float(storm) * 0.25

        roll = rng.uniform(-10.0, 12.0)
        score = skill - hazard + roll
        effects: list[EffectModel] = _ability_cost_effects(actor, action)
        factors = [
            f"{actor.name} operational rating {skill:.1f}",
            f"Environmental hazard penalty -{hazard:.1f}, variance {roll:+.1f} (score {score:.1f})",
        ]

        if score >= 55.0:
            outcome = "success"
            gain_mult = 1.0
            summary = f"{actor.name} nails '{action.ability_name or action.action_type}'."
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=actor.id,
                    key="momentum",
                    numeric_delta=12.0,
                    notes="Strong operational gain",
                )
            )
        elif score >= 35.0:
            outcome = "partial_success"
            gain_mult = 0.5
            summary = f"{actor.name} scrapes partial progress on '{action.ability_name or action.action_type}'."
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=actor.id,
                    key="momentum",
                    numeric_delta=5.0,
                    notes="Modest progress",
                )
            )
        else:
            outcome = "failure"
            gain_mult = 0.0
            summary = f"Harsh conditions wreck {actor.name}'s '{action.ability_name or action.action_type}'."
            effects.append(
                EffectModel(
                    effect_type="modify_attribute",
                    target_entity_id=actor.id,
                    key="momentum",
                    numeric_delta=-10.0,
                    notes="Setback",
                )
            )

        if gain_mult > 0:
            # Apply positive proposed effects scaled by outcome, or synthesize a grounded resource boost
            positive_proposed = [
                e for e in action.proposed_effects if e.effect_type in ("consume_resource", "modify_attribute", "modify_world_condition")
            ]
            if positive_proposed:
                for eff in positive_proposed:
                    if eff.numeric_delta is not None and eff.numeric_delta > 0:
                        effects.append(
                            eff.model_copy(update={"numeric_delta": round(eff.numeric_delta * gain_mult, 1)})
                        )
                    elif eff.effect_type == "modify_world_condition":
                        effects.append(eff)
            else:
                # Default grounded replenishment on first available survival/economic resource
                for candidate in ("power", "food", "oxygen", "treasury", "food_reserves", "resources"):
                    if candidate in actor.resources:
                        effects.append(
                            EffectModel(
                                effect_type="consume_resource",
                                target_entity_id=actor.id,
                                key=candidate,
                                numeric_delta=round(14.0 * gain_mult, 1),
                                notes=f"Yield from {action.ability_name or action.action_type}",
                            )
                        )
                        break

        return ActionResolution(
            action=action,
            outcome=outcome,  # type: ignore[arg-type]
            factors=factors,
            applied_effects=effects,
            resolver_used=self.name,
            summary=summary,
        )


class ResolverRegistry:
    """Registry of optional specialised mechanics resolvers."""

    def __init__(self, resolvers: list[MechanicResolver] | None = None) -> None:
        self._resolvers: list[MechanicResolver] = (
            list(resolvers)
            if resolvers is not None
            else [CombatResolver(), ResourceSurvivalResolver()]
        )

    def register(self, resolver: MechanicResolver) -> None:
        self._resolvers.append(resolver)

    def resolve_if_applicable(
        self, state: WorldState, action: ActionProposal, rng: random.Random
    ) -> ActionResolution | None:
        for resolver in self._resolvers:
            if resolver.can_handle(state, action):
                return resolver.resolve(state, action, rng)
        return None
