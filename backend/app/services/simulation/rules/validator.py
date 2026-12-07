"""Deterministic action, rule, and effect validator (zero eval, strict allowlist)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import get_args

from app.schemas.actions import ActionProposal, EffectModel, EffectType
from app.schemas.world import WorldState

SUPPORTED_EFFECT_TYPES: frozenset[str] = frozenset(get_args(EffectType))
VALID_STATUSES: frozenset[str] = frozenset({"active", "incapacitated", "eliminated", "inactive"})
MAX_ABS_NUMERIC_VALUE = 1e9


def _is_finite_number(val: object) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(float(val))
        and abs(float(val)) <= MAX_ABS_NUMERIC_VALUE
    )


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    reason: str | None = None


class WorldRulesValidator:
    """Validates proposed actions and effects deterministically against WorldState."""

    def validate_action(self, state: WorldState, action: ActionProposal) -> ValidationResult:
        # 1. Actor exists
        actor = state.entities.get(action.actor_id)
        if actor is None:
            return ValidationResult(False, f"Actor '{action.actor_id}' does not exist.")

        # 2. Actor is active
        if actor.status != "active":
            return ValidationResult(
                False,
                f"Actor '{actor.name}' cannot act because their status is '{actor.status}'.",
            )

        # 3. Target entities exist
        for target_id in action.target_ids:
            if target_id not in state.entities:
                return ValidationResult(False, f"Target entity '{target_id}' does not exist.")

        # 4. Ability availability & merged resource costs
        merged_costs: dict[str, float] = {k: float(v) for k, v in action.resource_costs.items() if v > 0}
        if action.ability_name:
            matched_ability = next(
                (a for a in actor.abilities if a.name.lower() == action.ability_name.lower()),
                None,
            )
            if matched_ability is None:
                return ValidationResult(
                    False,
                    f"Actor '{actor.name}' does not possess ability '{action.ability_name}'.",
                )
            if not matched_ability.available:
                return ValidationResult(
                    False,
                    f"Ability '{matched_ability.name}' is currently unavailable for '{actor.name}'.",
                )
            for res_key, cost in matched_ability.cost.items():
                if cost > 0:
                    merged_costs[res_key] = max(merged_costs.get(res_key, 0.0), float(cost))

        # 5. Required resources exist and stay above min_value
        for res_key, cost in merged_costs.items():
            res = actor.resources.get(res_key)
            if res is None:
                return ValidationResult(
                    False,
                    f"Actor '{actor.name}' lacks required resource '{res_key}'.",
                )
            if res.amount - cost < res.min_value:
                return ValidationResult(
                    False,
                    f"Insufficient '{res_key}' for '{actor.name}' "
                    f"(have {res.amount}, need {cost}, min {res.min_value}).",
                )

        # 6. Declarative active world rules
        for rule in state.world_rules:
            if not rule.active:
                continue
            if rule.applies_to_action_types and action.action_type.lower() in {
                t.lower() for t in rule.applies_to_action_types
            }:
                if rule.rule_type == "restriction" and not rule.required_resource:
                    return ValidationResult(
                        False,
                        f"Action type '{action.action_type}' is prohibited by world rule '{rule.name}'.",
                    )
            if action.ability_name and rule.blocked_abilities:
                if action.ability_name.lower() in {b.lower() for b in rule.blocked_abilities}:
                    return ValidationResult(
                        False,
                        f"Ability '{action.ability_name}' is prohibited by world rule '{rule.name}'.",
                    )
            if rule.required_resource and rule.min_resource_amount is not None:
                if not rule.applies_to_action_types or action.action_type.lower() in {
                    t.lower() for t in rule.applies_to_action_types
                }:
                    res = actor.resources.get(rule.required_resource)
                    if res is None or res.amount < rule.min_resource_amount:
                        return ValidationResult(
                            False,
                            f"Rule '{rule.name}' requires at least {rule.min_resource_amount} "
                            f"of '{rule.required_resource}'.",
                        )

        # 7. Proposed effects must be supported and well-formed
        for effect in action.proposed_effects:
            eff_check = self.validate_effect(state, effect)
            if not eff_check.is_valid:
                return eff_check

        return ValidationResult(True)

    def validate_effect(self, state: WorldState, effect: EffectModel) -> ValidationResult:
        if effect.effect_type not in SUPPORTED_EFFECT_TYPES:
            return ValidationResult(False, f"Unsupported effect type '{effect.effect_type}'.")

        et = effect.effect_type
        if et == "create_entity":
            if effect.new_entity is None:
                return ValidationResult(False, "create_entity effect requires new_entity payload.")
            if effect.new_entity.id in state.entities:
                return ValidationResult(
                    False, f"Cannot create entity '{effect.new_entity.id}': ID already exists."
                )
            return ValidationResult(True)

        if et == "modify_world_condition":
            if not effect.key:
                return ValidationResult(False, "modify_world_condition requires a key.")
            if effect.numeric_delta is not None and not _is_finite_number(effect.numeric_delta):
                return ValidationResult(False, "modify_world_condition numeric_delta is out of bounds.")
            if isinstance(effect.value, (int, float)) and not isinstance(effect.value, bool):
                if not _is_finite_number(effect.value):
                    return ValidationResult(False, "modify_world_condition numeric value is out of bounds.")
            return ValidationResult(True)

        # All other effects require an existing target entity
        if not effect.target_entity_id or effect.target_entity_id not in state.entities:
            return ValidationResult(
                False, f"Effect '{et}' references unknown target entity '{effect.target_entity_id}'."
            )

        target = state.entities[effect.target_entity_id]

        # Integrity invariant: an eliminated entity cannot be reactivated or mutated back to active
        if et == "activate_entity":
            if target.status == "eliminated":
                return ValidationResult(
                    False, f"Eliminated entity '{target.name}' cannot be reactivated."
                )
            return ValidationResult(True)

        if et == "change_status":
            if not isinstance(effect.value, str) or effect.value not in VALID_STATUSES:
                return ValidationResult(
                    False,
                    f"change_status requires a valid status in {sorted(VALID_STATUSES)}.",
                )
            if target.status == "eliminated" and effect.value != "eliminated":
                return ValidationResult(
                    False,
                    f"Eliminated entity '{target.name}' cannot transition to '{effect.value}'.",
                )
            return ValidationResult(True)

        if et == "move_entity":
            if not isinstance(effect.value, str) or effect.value not in state.locations:
                return ValidationResult(
                    False,
                    f"move_entity references unknown location '{effect.value}'.",
                )
            if target.status == "eliminated":
                return ValidationResult(False, f"Eliminated entity '{target.name}' cannot move.")
            return ValidationResult(True)

        if et == "modify_attribute":
            if not effect.key or effect.numeric_delta is None or not _is_finite_number(effect.numeric_delta):
                return ValidationResult(
                    False, "modify_attribute requires a key and finite numeric_delta."
                )
            return ValidationResult(True)

        if et == "set_attribute":
            if not effect.key or effect.value is None:
                return ValidationResult(False, "set_attribute requires a key and non-null value.")
            if isinstance(effect.value, (int, float)) and not isinstance(effect.value, bool):
                if not _is_finite_number(effect.value):
                    return ValidationResult(
                        False, f"set_attribute numeric value for '{effect.key}' is out of bounds."
                    )
            return ValidationResult(True)

        if et == "transfer_resource":
            if not effect.secondary_entity_id or effect.secondary_entity_id not in state.entities:
                return ValidationResult(
                    False,
                    f"transfer_resource references unknown recipient '{effect.secondary_entity_id}'.",
                )
            if not effect.key or effect.numeric_delta is None or not _is_finite_number(effect.numeric_delta) or effect.numeric_delta <= 0:
                return ValidationResult(
                    False, "transfer_resource requires a resource key and positive finite numeric_delta."
                )
            src_res = target.resources.get(effect.key)
            if src_res is None:
                return ValidationResult(
                    False, f"Entity '{target.id}' does not have resource '{effect.key}'."
                )
            if (src_res.amount - effect.numeric_delta) < src_res.min_value:
                return ValidationResult(
                    False,
                    f"Entity '{target.id}' lacks sufficient '{effect.key}' to transfer {effect.numeric_delta}.",
                )
            return ValidationResult(True)

        if et == "consume_resource":
            if not effect.key or effect.numeric_delta is None or not _is_finite_number(effect.numeric_delta):
                return ValidationResult(
                    False, "consume_resource requires a resource key and finite numeric_delta."
                )
            res = target.resources.get(effect.key)
            if res is None:
                return ValidationResult(
                    False, f"Entity '{target.id}' does not have resource '{effect.key}'."
                )
            if effect.numeric_delta < 0 and (res.amount + effect.numeric_delta) < res.min_value:
                return ValidationResult(
                    False,
                    f"Resource '{effect.key}' on '{target.id}' cannot drop below minimum {res.min_value}.",
                )
            return ValidationResult(True)

        if et == "change_relationship":
            if not effect.secondary_entity_id or effect.secondary_entity_id not in state.entities:
                return ValidationResult(
                    False,
                    f"change_relationship references unknown secondary entity '{effect.secondary_entity_id}'.",
                )
            if effect.numeric_delta is not None and not _is_finite_number(effect.numeric_delta):
                return ValidationResult(False, "change_relationship numeric_delta is out of bounds.")
            return ValidationResult(True)

        if et in ("add_status_effect", "remove_status_effect", "add_known_information"):
            if not isinstance(effect.value, str) or not effect.value.strip():
                return ValidationResult(False, f"Effect '{et}' requires a non-empty string value.")
            return ValidationResult(True)

        return ValidationResult(True)
