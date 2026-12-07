"""Authoritative StateManager — applies ONLY validated structured effects to WorldState."""

from __future__ import annotations

from app.schemas.actions import EffectModel
from app.schemas.world import RelationshipModel, WorldState
from app.services.simulation.rules.validator import WorldRulesValidator


class StateManager:
    """Owns all authoritative mutations to WorldState."""

    def __init__(self, validator: WorldRulesValidator | None = None) -> None:
        self._validator = validator or WorldRulesValidator()

    def apply_effects(self, state: WorldState, effects: list[EffectModel]) -> list[EffectModel]:
        """Validate and apply each effect sequentially, returning only committed effects."""
        committed: list[EffectModel] = []
        for eff in effects:
            check = self._validator.validate_effect(state, eff)
            if not check.is_valid:
                continue
            if self._apply_single(state, eff):
                committed.append(eff)
        return committed

    def _apply_single(self, state: WorldState, eff: EffectModel) -> bool:
        et = eff.effect_type

        if et == "create_entity" and eff.new_entity is not None:
            ent = eff.new_entity.model_copy(deep=True)
            if ent.location not in state.locations and state.locations:
                ent.location = next(iter(state.locations.keys()))
            state.entities[ent.id] = ent
            return True

        if et == "modify_world_condition" and eff.key:
            if eff.numeric_delta is not None and isinstance(
                state.environmental_conditions.get(eff.key), (int, float)
            ):
                prev = float(state.environmental_conditions[eff.key])  # type: ignore[arg-type]
                state.environmental_conditions[eff.key] = round(prev + eff.numeric_delta, 2)
                return True
            if eff.value is not None:
                state.environmental_conditions[eff.key] = eff.value
                return True
            return False

        if not eff.target_entity_id or eff.target_entity_id not in state.entities:
            return False

        target = state.entities[eff.target_entity_id]

        if et == "modify_attribute" and eff.key and eff.numeric_delta is not None:
            if eff.key == "momentum":
                target.momentum = round(max(0.0, min(100.0, target.momentum + eff.numeric_delta)), 1)
                if target.momentum <= 0.0 and target.status == "active":
                    target.status = "eliminated"
                return True
            current = target.attributes.get(eff.key, 0.0)
            if isinstance(current, (int, float)) and not isinstance(current, bool):
                updated = round(float(current) + eff.numeric_delta, 2)
                if eff.key in ("health", "morale", "political_stability", "durability"):
                    updated = max(0.0, min(100.0, updated))
                target.attributes[eff.key] = updated
                if eff.key == "health" and updated <= 0.0 and target.status == "active":
                    target.status = "incapacitated"
                return True
            return False

        if et == "set_attribute" and eff.key and eff.value is not None:
            if eff.key == "momentum" and isinstance(eff.value, (int, float)) and not isinstance(eff.value, bool):
                target.momentum = round(max(0.0, min(100.0, float(eff.value))), 1)
                if target.momentum <= 0.0 and target.status == "active":
                    target.status = "eliminated"
                return True
            val = eff.value
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                if eff.key in ("health", "morale", "political_stability", "durability"):
                    val = round(max(0.0, min(100.0, float(val))), 2)
                else:
                    val = round(max(-1e9, min(1e9, float(val))), 2)
            target.attributes[eff.key] = val
            if eff.key == "health" and isinstance(val, (int, float)) and val <= 0.0 and target.status == "active":
                target.status = "incapacitated"
            return True

        if et == "consume_resource" and eff.key and eff.numeric_delta is not None:
            res = target.resources.get(eff.key)
            if res is None:
                return False
            next_amount = res.amount + eff.numeric_delta
            if next_amount < res.min_value:
                next_amount = res.min_value
            if res.max_value is not None and next_amount > res.max_value:
                next_amount = res.max_value
            res.amount = round(next_amount, 2)
            return True

        if et == "transfer_resource" and eff.key and eff.secondary_entity_id and eff.numeric_delta:
            src_res = target.resources.get(eff.key)
            dst_ent = state.entities.get(eff.secondary_entity_id)
            if src_res is None or dst_ent is None or eff.numeric_delta <= 0:
                return False
            available = max(0.0, src_res.amount - src_res.min_value)
            transfer = min(eff.numeric_delta, available)
            if transfer <= 0:
                return False
            src_res.amount = round(src_res.amount - transfer, 2)
            dst_res = dst_ent.resources.get(eff.key)
            if dst_res is None:
                dst_ent.resources[eff.key] = src_res.model_copy(update={"amount": round(transfer, 2)})
            else:
                next_dst = dst_res.amount + transfer
                if dst_res.max_value is not None:
                    next_dst = min(next_dst, dst_res.max_value)
                dst_res.amount = round(next_dst, 2)
            return True

        if et == "change_status" and isinstance(eff.value, str):
            if target.status == "eliminated" and eff.value != "eliminated":
                return False
            if eff.value in ("active", "incapacitated", "eliminated", "inactive"):
                target.status = eff.value  # type: ignore[assignment]
                return True
            return False

        if et == "activate_entity":
            if target.status == "eliminated":
                return False
            target.status = "active"
            return True

        if et == "deactivate_entity":
            target.status = "inactive"
            return True

        if et == "add_status_effect" and isinstance(eff.value, str) and eff.value:
            if eff.value not in target.status_effects:
                target.status_effects.append(eff.value)
            return True

        if et == "remove_status_effect" and isinstance(eff.value, str):
            if eff.value in target.status_effects:
                target.status_effects.remove(eff.value)
                return True
            return False

        if et == "move_entity" and isinstance(eff.value, str) and eff.value in state.locations:
            target.location = eff.value
            return True

        if et == "change_relationship" and eff.secondary_entity_id:
            rel = target.relationships.get(eff.secondary_entity_id) or RelationshipModel()
            if eff.stance is not None:
                rel.stance = eff.stance
            if eff.numeric_delta is not None:
                rel.trust = round(max(-100.0, min(100.0, rel.trust + eff.numeric_delta)), 1)
            if eff.notes:
                rel.notes = eff.notes[:295]
            target.relationships[eff.secondary_entity_id] = rel
            return True

        if et == "add_known_information" and isinstance(eff.value, str) and eff.value:
            if eff.value not in target.known_information:
                target.known_information.append(eff.value[:280])
                if len(target.known_information) > 20:
                    target.known_information = target.known_information[-20:]
            return True

        return False
