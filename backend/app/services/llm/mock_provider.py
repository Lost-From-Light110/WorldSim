"""Deterministic Mock LLM provider for offline development, demos, and automated tests."""

from __future__ import annotations

import re
from typing import Any, TypeVar

from pydantic import BaseModel

from app.schemas.world import (
    AbilityModel,
    EntityModel,
    LocationModel,
    RelationshipModel,
    ResourceValue,
    WorldRuleModel,
    WorldSpecification,
)
from app.services.llm.base import LLMProvider, LLMProviderError

T = TypeVar("T", bound=BaseModel)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug[:40] or "entity"


class MockLLMProvider(LLMProvider):
    """Predictable, zero-credit LLM provider supporting open-ended scenarios and tests."""

    provider_name = "mock"

    @property
    def is_configured(self) -> bool:
        return True

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        prompt: str,
        response_model: type[T],
        task_name: str,
        context: dict[str, Any] | None = None,
    ) -> T:
        ctx = context or {}
        if task_name == "scenario_compiler":
            raw_prompt = ctx.get("user_prompt", prompt)
            spec = self._compile_scenario(str(raw_prompt))
            return response_model.model_validate(spec.model_dump())

        if task_name == "agent_decision":
            proposal = self._decide_agent_action(ctx)
            return response_model.model_validate(proposal)

        if task_name == "action_adjudication":
            adjudication = self._adjudicate_action(ctx)
            return response_model.model_validate(adjudication)

        if task_name == "world_narrator":
            narration = self._narrate_event(ctx)
            return response_model.model_validate(narration)

        if task_name == "intervention_interpreter":
            plan = self._interpret_intervention(ctx)
            return response_model.model_validate(plan)

        if task_name == "outcome_summariser":
            summary = self._summarise_outcome(ctx)
            return response_model.model_validate(summary)

        raise LLMProviderError(f"MockLLMProvider does not yet implement task '{task_name}'.")

    async def generate_text(
        self,
        *,
        system_instruction: str,
        prompt: str,
        task_name: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        return f"[Mock {task_name}] Processed request."

    def _compile_scenario(self, user_prompt: str) -> WorldSpecification:
        lower = user_prompt.lower()

        if ("goku" in lower and "saitama" in lower) or ("naruto" in lower and "ninja war" in lower):
            return self._fixture_fictional_combat(user_prompt)

        if "kingdom" in lower and ("war" in lower or "medieval" in lower):
            return self._fixture_strategic_warfare(user_prompt)

        if "mars" in lower and ("stranded" in lower or "surviv" in lower or "supplies" in lower):
            return self._fixture_mars_survival(user_prompt)

        return self._compile_generic_open_ended(user_prompt)

    def _fixture_fictional_combat(self, user_prompt: str) -> WorldSpecification:
        return WorldSpecification(
            title="Cross-Universe Convergence: Fourth Great Ninja War",
            description=(
                "Goku and Saitama arrive unexpectedly in the middle of the Fourth Great Ninja War, "
                "retaining their original capabilities while Naruto initially perceives them as hostile threats."
            ),
            setting=(
                "The fractured battlefields of the Allied Shinobi Forces during the Fourth Great Ninja War, "
                "scarred by chakra storms and fortified ridge lines."
            ),
            starting_conditions=[
                "A dimensional rift deposits Goku and Saitama onto the central ridge.",
                "Naruto Uzumaki arrives on patrol and mistakes both newcomers for enemy reinforcements.",
                "All participants retain their native power systems and abilities.",
            ],
            locations=[
                LocationModel(
                    id="central_battlefield",
                    name="Central War Battlefield",
                    description="Open cratered valley between Allied Shinobi positions and enemy vanguard.",
                    conditions=["high_ambient_chakra", "unstable_terrain"],
                ),
                LocationModel(
                    id="shinobi_command_ridge",
                    name="Shinobi Command Ridge",
                    description="Elevated staging ground overlooking the valley.",
                    conditions=["fortified", "high_visibility"],
                ),
            ],
            entities=[
                EntityModel(
                    id="goku",
                    name="Son Goku",
                    entity_type="fictional_character",
                    description="Saiyan martial artist seeking strong opponents while protecting innocents.",
                    personality="Competitive, observant, eager to test strong fighters, reluctant to harm bystanders.",
                    goals=[
                        "Test his strength against formidable opponents without causing unnecessary casualties",
                        "Understand the nature of this unfamiliar world and clarify misunderstandings",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Kamehameha",
                            description="Focused ki energy wave capable of overwhelming large threats.",
                            cost={"ki": 25},
                        ),
                        AbilityModel(
                            name="Instant Transmission",
                            description="Lock onto an energy signature and teleport instantaneously.",
                            cost={"ki": 10},
                        ),
                        AbilityModel(
                            name="Super Saiyan Transformation",
                            description="Amplifies speed and combat output at sustained ki expenditure.",
                            cost={"ki": 20},
                        ),
                    ],
                    attributes={"strength": 96, "speed": 95, "durability": 92, "combat_iq": 90},
                    resources={
                        "ki": ResourceValue(amount=100, min_value=0, max_value=100, unit="ki"),
                        "stamina": ResourceValue(amount=100, min_value=0, max_value=100, unit="pts"),
                    },
                    location="central_battlefield",
                    relationships={
                        "saitama": RelationshipModel(stance="neutral", trust=10, notes="Curious about his immense hidden power."),
                        "naruto": RelationshipModel(stance="suspicious", trust=-10, notes="Senses hostility but prefers a fair spar."),
                    },
                    known_information=[
                        "Arrived through an unexplained dimensional rift alongside a bald man in a yellow suit.",
                        "An orange-clad ninja with intense energy is approaching rapidly.",
                    ],
                ),
                EntityModel(
                    id="saitama",
                    name="Saitama",
                    entity_type="fictional_character",
                    description="Hero for fun whose casual physical strikes dwarf conventional limits.",
                    personality="Deadpan, reluctant to escalate, wants to get back home before missing a sale.",
                    goals=[
                        "Find a way back to his own universe without letting the situation spiral out of control",
                        "Defuse pointless fights unless directly provoked",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Normal Punch",
                            description="Deceptively casual strike with overwhelming kinetic force.",
                            cost={"focus": 5},
                        ),
                        AbilityModel(
                            name="Serious Sideways Jumps",
                            description="Creates an impenetrable wall of shockwaves through raw speed.",
                            cost={"focus": 15},
                        ),
                    ],
                    attributes={"strength": 100, "speed": 98, "durability": 100, "composure": 95},
                    resources={
                        "focus": ResourceValue(amount=100, min_value=0, max_value=100, unit="pts"),
                        "stamina": ResourceValue(amount=100, min_value=0, max_value=100, unit="pts"),
                    },
                    location="central_battlefield",
                    relationships={
                        "goku": RelationshipModel(stance="neutral", trust=15, notes="Enthusiastic stranger who seems friendly enough."),
                        "naruto": RelationshipModel(stance="neutral", trust=0, notes="Assumes this ninja is confused."),
                    },
                    known_information=[
                        "Was walking home with groceries before appearing on a rocky battlefield.",
                        "Local fighters appear to be in the middle of a major war.",
                    ],
                ),
                EntityModel(
                    id="naruto",
                    name="Naruto Uzumaki",
                    entity_type="fictional_character",
                    description="Jinchuriki of the Nine-Tails fighting to protect the Allied Shinobi Forces.",
                    personality="Determined, fiercely protective of comrades, willing to negotiate once truth is clear.",
                    goals=[
                        "Protect the Allied Shinobi Forces from unknown intruders",
                        "Assess whether Goku and Saitama are allied with the enemy",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Shadow Clone Jutsu",
                            description="Creates solid clones to scout, flank, and test enemy capabilities.",
                            cost={"chakra": 15},
                        ),
                        AbilityModel(
                            name="Rasenshuriken",
                            description="High-density wind-style chakra projectile.",
                            cost={"chakra": 30},
                        ),
                    ],
                    attributes={"strength": 84, "speed": 88, "durability": 85, "perception": 86},
                    resources={
                        "chakra": ResourceValue(amount=100, min_value=0, max_value=100, unit="chakra"),
                        "stamina": ResourceValue(amount=100, min_value=0, max_value=100, unit="pts"),
                    },
                    location="central_battlefield",
                    relationships={
                        "goku": RelationshipModel(stance="hostile", trust=-45, notes="Mistaken for an unknown enemy combatant."),
                        "saitama": RelationshipModel(stance="suspicious", trust=-35, notes="Unreadable presence; treated with caution."),
                    },
                    known_information=[
                        "The Fourth Great Ninja War is active on all fronts.",
                        "Two unrecognised figures just appeared inside Allied perimeter.",
                    ],
                ),
            ],
            world_rules=[
                WorldRuleModel(
                    id="preserve_native_powers",
                    name="Native Power Systems Retained",
                    description="Ki, physical limit-breaking, and chakra each function according to their original mechanics.",
                    rule_type="mechanic",
                ),
                WorldRuleModel(
                    id="no_zero_resource_abilities",
                    name="Energy Expenditure Required",
                    description="Entities cannot execute abilities if they lack the required energy or resource.",
                    rule_type="restriction",
                ),
                WorldRuleModel(
                    id="eliminated_stays_out",
                    name="Persistent Incapacitation",
                    description="Incapacitated or eliminated entities cannot act until explicitly restored.",
                    rule_type="invariant",
                ),
            ],
            environmental_conditions={
                "battlefield_stability": "fragile",
                "visibility": "clear",
                "war_escalation": 65,
            },
            likely_mechanics=["combat", "diplomacy", "movement"],
            assumptions=[
                "Naruto starts at the central battlefield rather than headquarters so initial contact occurs immediately.",
                "Saitama starts restrained rather than immediately using lethal force.",
                "Ki, chakra, and focus are normalised to 0–100 scales for consistent resource tracking.",
            ],
            is_real_world_hypothetical=False,
        )

    def _fixture_strategic_warfare(self, user_prompt: str) -> WorldSpecification:
        return WorldSpecification(
            title="War of the Two Crowns",
            description=(
                "Two medieval kingdoms with asymmetric military forces, finite treasuries, and competing "
                "political ambitions enter an open conflict over a fertile border valley."
            ),
            setting=(
                "The contested Vale of Oakhaven separating the fortified northern Kingdom of Valenhold "
                "and the maritime southern Kingdom of Aurelia."
            ),
            starting_conditions=[
                "Border diplomacy collapses after a disputed tariff and fortress seizure.",
                "Both kingdoms mobilise garrisons while watching neutral baronies for alliances.",
            ],
            locations=[
                LocationModel(
                    id="oakhaven_valley",
                    name="Vale of Oakhaven",
                    description="Fertile agricultural corridor with key river crossings.",
                    conditions=["contested", "autumn_harvest"],
                ),
                LocationModel(
                    id="valenhold_citadel",
                    name="Valenhold Citadel",
                    description="Mountain stronghold of the northern crown.",
                    conditions=["fortified"],
                ),
                LocationModel(
                    id="aurelia_port",
                    name="Port Aurelia",
                    description="Wealthy southern trade capital and naval base.",
                    conditions=["prosperous_trade"],
                ),
            ],
            entities=[
                EntityModel(
                    id="kingdom_valenhold",
                    name="Kingdom of Valenhold",
                    entity_type="kingdom",
                    description="Disciplined northern realm boasting heavy infantry and mountain fortresses, but strained grain reserves.",
                    personality="Militaristic, resolute, seeks decisive territorial control before winter.",
                    goals=[
                        "Capture the Vale of Oakhaven to secure long-term food supply",
                        "Maintain political stability among northern nobles",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Armoured Advance",
                            description="Deploy heavy infantry to seize strategic terrain.",
                            cost={"treasury": 120, "food_reserves": 80},
                        ),
                        AbilityModel(
                            name="Diplomatic Envoy",
                            description="Offer territorial concessions or trade guarantees to win allies.",
                            cost={"treasury": 50},
                        ),
                    ],
                    attributes={
                        "military_strength": 85,
                        "political_stability": 74,
                        "territory_control": 52,
                    },
                    resources={
                        "treasury": ResourceValue(amount=600, min_value=0, max_value=2000, unit="gold"),
                        "food_reserves": ResourceValue(amount=420, min_value=0, max_value=1500, unit="tons"),
                        "manpower": ResourceValue(amount=12000, min_value=0, max_value=25000, unit="troops"),
                    },
                    location="valenhold_citadel",
                    relationships={
                        "kingdom_aurelia": RelationshipModel(stance="hostile", trust=-70, notes="Primary rival for Oakhaven."),
                        "free_baronies": RelationshipModel(stance="neutral", trust=10, notes="Potential swing ally."),
                    },
                    known_information=[
                        "Valenhold holds superior heavy infantry but faces winter food pressure.",
                        "Aurelia relies heavily on maritime trade revenues.",
                    ],
                ),
                EntityModel(
                    id="kingdom_aurelia",
                    name="Kingdom of Aurelia",
                    entity_type="kingdom",
                    description="Prosperous maritime kingdom with deep gold reserves, mercenary networks, and smaller standing army.",
                    personality="Calculating, diplomatic, favours economic pressure and coalition warfare.",
                    goals=[
                        "Block Valenhold's expansion and preserve southern trade dominance",
                        "Win the Free Baronies into a defensive alliance",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Hire Mercenary Company",
                            description="Bolster military strength using treasury reserves.",
                            cost={"treasury": 180},
                        ),
                        AbilityModel(
                            name="Trade Embargo",
                            description="Restrict supply shipments to pressure an opponent's economy.",
                            cost={"treasury": 60},
                        ),
                    ],
                    attributes={
                        "military_strength": 66,
                        "political_stability": 82,
                        "territory_control": 48,
                    },
                    resources={
                        "treasury": ResourceValue(amount=1100, min_value=0, max_value=3000, unit="gold"),
                        "food_reserves": ResourceValue(amount=650, min_value=0, max_value=1500, unit="tons"),
                        "manpower": ResourceValue(amount=8500, min_value=0, max_value=20000, unit="troops"),
                    },
                    location="aurelia_port",
                    relationships={
                        "kingdom_valenhold": RelationshipModel(stance="hostile", trust=-65, notes="Northern aggressor."),
                        "free_baronies": RelationshipModel(stance="friendly", trust=25, notes="Active trade partners."),
                    },
                    known_information=[
                        "Aurelia can outspend Valenhold in a prolonged war.",
                        "Direct pitched battle against Valenhold heavy infantry is risky.",
                    ],
                ),
                EntityModel(
                    id="free_baronies",
                    name="League of Free Baronies",
                    entity_type="organisation",
                    description="Coalition of independent border lords controlling river crossings in Oakhaven.",
                    personality="Opportunistic, self-preserving, aligns with whoever protects their autonomy.",
                    goals=[
                        "Preserve border autonomy and avoid devastation of local towns",
                        "Extract favourable treaties from the stronger or more reliable crown",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Fortify Crossings",
                            description="Raise levies and control bridge tolls across Oakhaven.",
                            cost={"treasury": 40},
                        ),
                        AbilityModel(
                            name="Sign Alliance Pact",
                            description="Formally pledge military and logistical support to a kingdom.",
                            cost={},
                        ),
                    ],
                    attributes={
                        "military_strength": 42,
                        "political_stability": 68,
                        "territory_control": 20,
                    },
                    resources={
                        "treasury": ResourceValue(amount=320, min_value=0, max_value=1000, unit="gold"),
                        "food_reserves": ResourceValue(amount=500, min_value=0, max_value=1000, unit="tons"),
                    },
                    location="oakhaven_valley",
                    relationships={
                        "kingdom_valenhold": RelationshipModel(stance="suspicious", trust=-10, notes="Wary of annexation."),
                        "kingdom_aurelia": RelationshipModel(stance="friendly", trust=20, notes="Values maritime trade."),
                    },
                    known_information=[
                        "Both crowns are courting the baronies for passage rights.",
                    ],
                ),
            ],
            world_rules=[
                WorldRuleModel(
                    id="treasury_solvency",
                    name="No Deficit Spending",
                    description="Kingdoms cannot execute actions requiring more gold or food than they possess.",
                    rule_type="restriction",
                ),
                WorldRuleModel(
                    id="seasonal_supply",
                    name="Winter Attrition",
                    description="Prolonged military campaigns steadily drain food reserves and political stability.",
                    rule_type="condition",
                ),
            ],
            environmental_conditions={
                "season": "late_autumn",
                "trade_routes": "strained",
                "war_exhaustion": 15,
            },
            likely_mechanics=["strategy", "diplomacy", "economy", "resource_management"],
            assumptions=[
                "Added the League of Free Baronies as a neutral border faction so alliance shifts can emerge.",
                "Named the two kingdoms Valenhold and Aurelia with asymmetric military vs economic strengths.",
            ],
            is_real_world_hypothetical=False,
        )

    def _fixture_mars_survival(self, user_prompt: str) -> WorldSpecification:
        return WorldSpecification(
            title="Red Horizon: Stranded on Mars",
            description=(
                "A ten-person Mars expedition is cut off after a severe dust storm disables long-range "
                "communications and damages the primary solar array."
            ),
            setting=(
                "Ares Base Alpha in Jezero Crater, Mars — an isolated modular habitat facing sub-zero "
                "nights, fine regolith dust, and dwindling oxygen, water, and rations."
            ),
            starting_conditions=[
                "Long-range orbital relay is offline with no rescue window confirmed.",
                "Primary solar array output is down to 45% capacity.",
                "Crew morale is tense as rationing debates begin.",
            ],
            locations=[
                LocationModel(
                    id="habitat_core",
                    name="Ares Base Habitat Core",
                    description="Pressurised living dome housing life support and food stores.",
                    conditions=["pressurised", "low_power"],
                ),
                LocationModel(
                    id="solar_ridge",
                    name="Solar & Relay Ridge",
                    description="Exposed ridge holding dust-covered solar panels and the damaged antenna.",
                    conditions=["unpressurised", "dust_hazard"],
                ),
            ],
            entities=[
                EntityModel(
                    id="cmdr_elena_vasquez",
                    name="Commander Elena Vasquez",
                    entity_type="human",
                    description="Mission commander responsible for keeping all ten crew members alive.",
                    personality="Disciplined, calm under pressure, prioritises strict rationing and safety protocols.",
                    goals=[
                        "Stabilise life-support systems and stretch supplies until communication is restored",
                        "Keep crew cohesion intact under extreme stress",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Enforce Ration Protocol",
                            description="Reduces daily consumption at the cost of crew morale.",
                            cost={"stamina": 10},
                        ),
                        AbilityModel(
                            name="Coordinate EVA Team",
                            description="Organises a structured surface repair mission with safety checks.",
                            cost={"oxygen": 12, "power": 10},
                        ),
                    ],
                    attributes={"leadership": 90, "morale": 72, "health": 94},
                    resources={
                        "oxygen": ResourceValue(amount=85, min_value=0, max_value=100, unit="hrs"),
                        "food": ResourceValue(amount=70, min_value=0, max_value=100, unit="rations"),
                        "power": ResourceValue(amount=55, min_value=0, max_value=100, unit="kWh"),
                        "stamina": ResourceValue(amount=88, min_value=0, max_value=100, unit="pts"),
                    },
                    location="habitat_core",
                    relationships={
                        "eng_marcus_chen": RelationshipModel(stance="allied", trust=65, notes="Relies on his engineering skill."),
                        "botanist_priya_nair": RelationshipModel(stance="friendly", trust=55, notes="Supports hydroponics expansion."),
                        "geologist_viktor_krol": RelationshipModel(stance="suspicious", trust=-15, notes="Disagrees over risky solo EVAs."),
                    },
                    known_information=[
                        "Habitat oxygen scrubbers need spare filters within 10 sols.",
                        "Solar array cleaning could restore 35% power output.",
                    ],
                ),
                EntityModel(
                    id="eng_marcus_chen",
                    name="Marcus Chen (Systems Engineer)",
                    entity_type="human",
                    description="Lead hardware engineer capable of repairing the relay and power grid.",
                    personality="Analytical, resourceful, willing to improvise with salvaged rover parts.",
                    goals=[
                        "Restore full solar power and jury-rig a low-gain distress beacon",
                        "Prevent catastrophic habitat power loss",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Repair Solar Array",
                            description="Clears regolith and bypasses shorted cells to boost power reserves.",
                            cost={"oxygen": 15, "stamina": 20},
                        ),
                        AbilityModel(
                            name="Salvage Rover Components",
                            description="Harvests spare electronics for the communications relay.",
                            cost={"oxygen": 10, "stamina": 15},
                        ),
                    ],
                    attributes={"engineering": 94, "morale": 68, "health": 90},
                    resources={
                        "oxygen": ResourceValue(amount=85, min_value=0, max_value=100, unit="hrs"),
                        "power": ResourceValue(amount=55, min_value=0, max_value=100, unit="kWh"),
                        "stamina": ResourceValue(amount=84, min_value=0, max_value=100, unit="pts"),
                    },
                    location="habitat_core",
                    relationships={
                        "cmdr_elena_vasquez": RelationshipModel(stance="allied", trust=65, notes="Respects her leadership."),
                        "geologist_viktor_krol": RelationshipModel(stance="neutral", trust=10, notes="Needs Viktor's terrain knowledge."),
                    },
                    known_information=[
                        "The high-gain dish actuator is jammed, but rover transceivers can be repurposed.",
                    ],
                ),
                EntityModel(
                    id="botanist_priya_nair",
                    name="Dr. Priya Nair (Astrobotanist)",
                    entity_type="human",
                    description="Biologist managing the fragile hydroponics bay and medical supplies.",
                    personality="Empathetic, methodical, fiercely protective of the crop modules.",
                    goals=[
                        "Keep hydroponic crops alive to supplement dwindling food and oxygen",
                        "Monitor crew physical and psychological health",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Optimise Hydroponics",
                            description="Adjusts nutrient cycles to yield emergency calories and O2.",
                            cost={"power": 12, "stamina": 12},
                        ),
                        AbilityModel(
                            name="Medbay Triage",
                            description="Treats fatigue and hypoxia to restore crew health and morale.",
                            cost={"stamina": 10},
                        ),
                    ],
                    attributes={"science": 91, "morale": 76, "health": 92},
                    resources={
                        "food": ResourceValue(amount=70, min_value=0, max_value=100, unit="rations"),
                        "power": ResourceValue(amount=55, min_value=0, max_value=100, unit="kWh"),
                        "stamina": ResourceValue(amount=86, min_value=0, max_value=100, unit="pts"),
                    },
                    location="habitat_core",
                    relationships={
                        "cmdr_elena_vasquez": RelationshipModel(stance="friendly", trust=55, notes="Aligned on long-term survival."),
                    },
                    known_information=[
                        "If habitat temperature drops below -5C, the crop yield will be lost.",
                    ],
                ),
                EntityModel(
                    id="geologist_viktor_krol",
                    name="Viktor Krol (Field Geologist)",
                    entity_type="human",
                    description="Veteran surface specialist who represents the six remaining field technicians.",
                    personality="Blunt, risk-tolerant, frustrated by overly cautious command protocols.",
                    goals=[
                        "Locate subsurface ice deposits near the crater rim to secure water",
                        "Push for bolder action before supplies run dry",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Crater Ice Survey",
                            description="Ventures outside to drill for usable water ice.",
                            cost={"oxygen": 18, "stamina": 22},
                        ),
                    ],
                    attributes={"survival": 88, "morale": 54, "health": 91},
                    resources={
                        "oxygen": ResourceValue(amount=85, min_value=0, max_value=100, unit="hrs"),
                        "stamina": ResourceValue(amount=90, min_value=0, max_value=100, unit="pts"),
                    },
                    location="habitat_core",
                    relationships={
                        "cmdr_elena_vasquez": RelationshipModel(stance="suspicious", trust=-20, notes="Thinks she is too conservative."),
                    },
                    known_information=[
                        "Seismic scans earlier in the mission hinted at shallow ice 1.2 km east.",
                    ],
                ),
            ],
            world_rules=[
                WorldRuleModel(
                    id="mars_resource_floor",
                    name="Strict Survival Resource Limits",
                    description="Oxygen, power, and food cannot drop below zero; depletion causes severe health consequences.",
                    rule_type="restriction",
                ),
                WorldRuleModel(
                    id="dust_storm_hazard",
                    name="Martian Dust & Radiation",
                    description="Surface EVAs consume extra oxygen and risk equipment wear during dust storms.",
                    rule_type="condition",
                ),
            ],
            environmental_conditions={
                "atmosphere": "unbreathable_co2",
                "dust_storm_intensity": 60,
                "comms_status": "offline",
                "temperature_c": -62,
            },
            likely_mechanics=["survival", "resource_management", "diplomacy"],
            assumptions=[
                "Modelled 4 named key crew leads representing the 10 stranded astronauts so turn pacing remains crisp and legible.",
                "Shared habitat supplies are tracked on each lead's actionable reserves for deterministic enforcement.",
            ],
            is_real_world_hypothetical=False,
        )

    def _compile_generic_open_ended(self, user_prompt: str) -> WorldSpecification:
        """Dynamically synthesize a valid world for any arbitrary user-defined scenario."""
        clean = " ".join(user_prompt.strip().split())
        short_title = clean[:64].rstrip(".,;:") + ("..." if len(clean) > 64 else "")
        title = f"Simulation: {short_title}"

        # Extract candidate proper nouns or fallback to two contrasting factions/actors
        proper_nouns = re.findall(r"\b[A-Z][a-zA-Z0-9_-]{2,}\b", clean)
        stop = {"The", "And", "But", "For", "With", "Into", "From", "Two", "Three", "Create", "Simulate", "When", "After"}
        unique_names: list[str] = []
        for noun in proper_nouns:
            if noun not in stop and noun not in unique_names:
                unique_names.append(noun)
            if len(unique_names) >= 3:
                break

        if len(unique_names) < 2:
            unique_names = ["Primary Faction", "Rival Contender"]

        entities: list[EntityModel] = []
        for idx, name in enumerate(unique_names):
            ent_id = _slugify(name)
            other_ids = [_slugify(n) for n in unique_names if n != name]
            entities.append(
                EntityModel(
                    id=ent_id,
                    name=name,
                    entity_type="autonomous_actor",
                    description=f"Key participant in the scenario: {clean[:180]}",
                    personality="Strategic, adaptive, and driven by competing objectives."
                    if idx % 2 == 0
                    else "Cautious, analytical, and quick to exploit openings.",
                    goals=[
                        f"Advance {name}'s position within the scenario",
                        "Adapt to rival moves and preserve core resources",
                    ],
                    abilities=[
                        AbilityModel(
                            name="Strategic Initiative",
                            description="Commit resources to seize advantage or alter the situation.",
                            cost={"resources": 15},
                        ),
                        AbilityModel(
                            name="Negotiate or Counter",
                            description="Respond diplomatically or defensively to emerging developments.",
                            cost={"resources": 5},
                        ),
                    ],
                    attributes={"influence": 65 + idx * 5, "resilience": 75, "readiness": 70},
                    resources={
                        "resources": ResourceValue(amount=100, min_value=0, max_value=200, unit="pts"),
                    },
                    location="primary_arena",
                    relationships={
                        oid: RelationshipModel(stance="rival" if idx == 0 else "suspicious", trust=-15, notes="Competing interests.")
                        for oid in other_ids
                    },
                    known_information=[f"Aware of the opening situation: {clean[:160]}"],
                )
            )

        is_real_world = any(
            kw in clean.lower()
            for kw in (
                "country",
                "economy",
                "economic",
                "company",
                "corp",
                "price",
                "startup",
                "corporation",
                "market",
                "policy",
                "government",
            )
        )

        return WorldSpecification(
            title=title,
            description=clean[:500],
            setting=f"Dynamic environment derived from user prompt: {clean[:300]}",
            starting_conditions=[
                "Initial world state established from user description.",
                "All participating entities begin active with baseline resources.",
            ],
            locations=[
                LocationModel(
                    id="primary_arena",
                    name="Primary Arena",
                    description="Main focal setting of the scenario.",
                    conditions=["active"],
                )
            ],
            entities=entities,
            world_rules=[
                WorldRuleModel(
                    id="resource_conservation",
                    name="Resource Limits Enforced",
                    description="Entities cannot spend resources they do not possess.",
                    rule_type="restriction",
                ),
                WorldRuleModel(
                    id="persistent_consequences",
                    name="Persistent Consequences",
                    description="State changes and entity eliminations persist across subsequent turns.",
                    rule_type="invariant",
                ),
            ],
            environmental_conditions={"tension": 50, "stability": "fluid"},
            likely_mechanics=["strategy", "resource_management"],
            assumptions=[
                "Generated using the offline Mock LLM provider; configure GEMINI_API_KEY and LLM_PROVIDER=gemini for full AI world synthesis.",
                "Inferred participating entities and baseline resource pools from the prompt.",
            ],
            is_real_world_hypothetical=is_real_world,
        )

    def _decide_agent_action(self, ctx: dict[str, Any]) -> dict[str, Any]:
        """Data-driven, domain-independent mock decision maker using only scoped perception."""
        perception = ctx.get("perception", {})
        self_data = perception.get("self", {})
        visible = [v for v in perception.get("visible_entities", []) if v.get("status") == "active"]
        turn = int(ctx.get("turn", 1))

        actor_id = self_data.get("id", ctx.get("entity_id", "unknown"))
        actor_name = self_data.get("name", actor_id)
        personality = str(self_data.get("personality", "")).lower()
        abilities = self_data.get("abilities", [])
        resources = self_data.get("resources", {})
        goals = self_data.get("goals", [])
        primary_goal = goals[0] if goals else "advance its objectives"

        # Find affordable abilities
        affordable: list[dict[str, Any]] = []
        for ab in abilities:
            costs = ab.get("cost", {})
            can_pay = True
            for res_k, cost_v in costs.items():
                res = resources.get(res_k)
                if res is None or (float(res.get("amount", 0)) - float(cost_v)) < float(res.get("min_value", 0)):
                    can_pay = False
                    break
            if can_pay:
                affordable.append(ab)

        # Pick ability rotating by turn for variety
        chosen_ability = affordable[(turn - 1) % len(affordable)] if affordable else None
        ability_name = chosen_ability["name"] if chosen_ability else None
        ability_desc = chosen_ability["description"] if chosen_ability else ""
        ability_costs = dict(chosen_ability.get("cost", {})) if chosen_ability else {}

        # Pick target based on relationships
        hostile_targets = [
            v for v in visible
            if (v.get("relationship_from_self") or {}).get("stance") in ("hostile", "rival", "suspicious")
        ]
        friendly_targets = [
            v for v in visible
            if (v.get("relationship_from_self") or {}).get("stance") in ("neutral", "friendly", "allied")
        ]

        ab_lower = (ability_name or "").lower() + " " + ability_desc.lower()
        if any(kw in ab_lower for kw in ("repair", "hydroponic", "ration", "salvage", "triage", "survey", "eva")):
            action_type = "survival"
            target_ids = []
            desc = f"{actor_name} executes {ability_name} to stabilise critical reserves."
            proposed_effects = []
            if "power" in resources:
                proposed_effects.append(
                    {
                        "effect_type": "consume_resource",
                        "target_entity_id": actor_id,
                        "key": "power",
                        "numeric_delta": 14.0,
                        "notes": f"Recovered via {ability_name}",
                    }
                )
            elif "food" in resources:
                proposed_effects.append(
                    {
                        "effect_type": "consume_resource",
                        "target_entity_id": actor_id,
                        "key": "food",
                        "numeric_delta": 10.0,
                        "notes": f"Yield from {ability_name}",
                    }
                )
        elif any(kw in ab_lower for kw in ("envoy", "alliance", "pact", "negotiate", "embargo")):
            action_type = "diplomacy"
            target = (friendly_targets or hostile_targets or visible)[0] if visible else None
            target_ids = [target["id"]] if target else []
            target_label = target["name"] if target else "the surrounding factions"
            desc = f"{actor_name} uses {ability_name} toward {target_label} to shift the balance of power."
            proposed_effects = []
        elif hostile_targets and (
            any(kw in ab_lower for kw in ("punch", "kamehameha", "rasen", "clone", "advance", "mercenary", "strike", "jump"))
            or any(kw in personality for kw in ("competitive", "militaristic", "protective", "aggressive", "strategic"))
        ):
            action_type = "combat"
            target = hostile_targets[(turn - 1) % len(hostile_targets)]
            target_ids = [target["id"]]
            desc = (
                f"{actor_name} launches {ability_name} against {target['name']}."
                if ability_name
                else f"{actor_name} presses an offensive move against {target['name']}."
            )
            proposed_effects = []
        elif visible:
            action_type = "diplomacy" if "cautious" in personality or "reluctant" in personality else "strategy"
            target = visible[(turn - 1) % len(visible)]
            target_ids = [target["id"]]
            desc = (
                f"{actor_name} applies {ability_name} while assessing {target['name']}."
                if ability_name
                else f"{actor_name} probes {target['name']}'s intentions and repositions strategically."
            )
            proposed_effects = []
        else:
            action_type = "strategy"
            target_ids = []
            desc = f"{actor_name} consolidates its position to pursue: {primary_goal}."
            proposed_effects = []

        return {
            "actor_id": actor_id,
            "action_description": desc,
            "action_type": action_type,
            "target_ids": target_ids,
            "intent": primary_goal[:250],
            "ability_name": ability_name,
            "preconditions": [],
            "resource_costs": ability_costs,
            "proposed_effects": proposed_effects,
            "risk_level": "high" if action_type == "combat" else "medium",
        }

    def _adjudicate_action(self, ctx: dict[str, Any]) -> dict[str, Any]:
        """Structured fallback adjudication for diplomacy, strategy, and open-ended actions."""
        state = ctx.get("state", {})
        actor = state.get("actor", {})
        targets = state.get("targets", [])
        action = ctx.get("action", {})
        turn = int(state.get("turn", 1))

        actor_id = actor.get("id", action.get("actor_id"))
        actor_name = actor.get("name", actor_id)
        action_type = str(action.get("action_type", "general")).lower()
        effects: list[dict[str, Any]] = []

        # Deduct declared resource costs safely
        actor_resources = actor.get("resources", {})
        for res_k, cost_v in (action.get("resource_costs") or {}).items():
            if res_k in actor_resources and float(cost_v) > 0:
                effects.append(
                    {
                        "effect_type": "consume_resource",
                        "target_entity_id": actor_id,
                        "key": res_k,
                        "numeric_delta": -round(float(cost_v), 2),
                        "notes": f"Committed to {action.get('ability_name') or action_type}",
                    }
                )

        if action_type == "diplomacy" and targets:
            target = targets[0]
            target_id = target["id"]
            is_embargo = "embargo" in str(action.get("ability_name", "")).lower()
            if is_embargo:
                effects.append(
                    {
                        "effect_type": "change_relationship",
                        "target_entity_id": target_id,
                        "secondary_entity_id": actor_id,
                        "stance": "hostile",
                        "numeric_delta": -15.0,
                        "notes": f"Economic pressure applied by {actor_name}",
                    }
                )
                effects.append(
                    {
                        "effect_type": "modify_attribute",
                        "target_entity_id": actor_id,
                        "key": "momentum",
                        "numeric_delta": 10.0,
                        "notes": "Economic leverage gained",
                    }
                )
                effects.append(
                    {
                        "effect_type": "modify_attribute",
                        "target_entity_id": target_id,
                        "key": "momentum",
                        "numeric_delta": -9.0,
                        "notes": "Squeezed by embargo",
                    }
                )
                outcome = "success"
                summary = f"{actor_name}'s embargo squeezes {target['name']}'s supply lines."
            else:
                trust_delta = 12.0 if turn % 2 == 1 else 8.0
                effects.append(
                    {
                        "effect_type": "change_relationship",
                        "target_entity_id": target_id,
                        "secondary_entity_id": actor_id,
                        "stance": "friendly" if trust_delta >= 12.0 else "neutral",
                        "numeric_delta": trust_delta,
                        "notes": f"Diplomatic win for {actor_name}",
                    }
                )
                effects.append(
                    {
                        "effect_type": "modify_attribute",
                        "target_entity_id": actor_id,
                        "key": "momentum",
                        "numeric_delta": 9.0,
                        "notes": "Diplomatic momentum",
                    }
                )
                effects.append(
                    {
                        "effect_type": "add_known_information",
                        "target_entity_id": actor_id,
                        "value": f"Turn {turn}: {target['name']} responded openly to diplomatic contact.",
                    }
                )
                outcome = "success"
                summary = f"{actor_name} wins over {target['name']} with a sharp diplomatic move."
            factors = [
                f"{actor_name} leveraged diplomatic positioning on Turn {turn}",
                f"{target['name']} weighed alliances and pressure",
            ]
        else:
            outcome = "success" if turn % 3 != 0 else "partial_success"
            effects.append(
                {
                    "effect_type": "modify_attribute",
                    "target_entity_id": actor_id,
                    "key": "momentum",
                    "numeric_delta": 12.0 if outcome == "success" else 5.0,
                    "notes": "Strategic surge",
                }
            )
            if targets:
                effects.append(
                    {
                        "effect_type": "modify_attribute",
                        "target_entity_id": targets[0]["id"],
                        "key": "momentum",
                        "numeric_delta": -8.0 if outcome == "success" else -3.0,
                        "notes": "Outmanoeuvred",
                    }
                )
            summary = f"{actor_name} seizes the initiative ({outcome.replace('_', ' ')})."
            factors = [
                f"{actor_name} executed a focused strategic move on Turn {turn}",
            ]

        return {
            "outcome": outcome,
            "factors": factors,
            "applied_effects": effects,
            "summary": summary,
        }

    def _narrate_event(self, ctx: dict[str, Any]) -> dict[str, Any]:
        """Grounds narration strictly in the committed resolution & applied effects."""
        turn = ctx.get("turn_number", 1)
        actor = ctx.get("actor_name", "An entity")
        targets = ctx.get("target_names", [])
        action_type = str(ctx.get("action_type", "action")).lower()
        ability = ctx.get("ability_name")
        outcome = str(ctx.get("outcome", "success"))
        summary = ctx.get("summary", "")
        rejected = ctx.get("rejected_reason")
        applied = ctx.get("applied_effects", [])

        category_map = {
            "combat": "combat",
            "attack": "combat",
            "diplomacy": "diplomacy",
            "survival": "decision",
            "strategy": "decision",
        }
        event_type = category_map.get(action_type, "action")

        if outcome == "invalid":
            title = f"{actor} Blocked"
            narration = f"{actor} couldn't pull it off — {rejected or 'blocked by world rules'}."
            return {"title": title, "event_type": "consequence", "narration": narration}

        if ability:
            title = f"{actor}: {ability}"
        elif targets:
            title = f"{actor} vs {targets[0]}"
        else:
            title = f"{actor} Makes a Move"

        narration = summary.strip() or ctx.get("action_description", f"{actor} acts.")
        return {"title": title[:120], "event_type": event_type, "narration": narration}

    def _interpret_intervention(self, ctx: dict[str, Any]) -> dict[str, Any]:
        """Parse any mid-simulation user twist into valid EffectModels."""
        instruction = str(ctx.get("instruction", "")).strip()
        lower = instruction.lower()
        state = ctx.get("state", {})
        entities = state.get("entities", [])
        locations = state.get("locations", ["central_area"])
        default_loc = locations[0] if locations else "central_area"

        effects: list[dict[str, Any]] = []
        new_rules: list[dict[str, Any]] = []

        # Case 1: Introducing a new character / entity (e.g. "Madara enters the battlefield")
        if any(kw in lower for kw in ("enter", "introduc", "appear", "joins", "arrives", "drops in", "add ")):
            proper = re.findall(r"\b[A-Z][a-zA-Z0-9_-]{2,}\b", instruction)
            stop = {"The", "And", "Into", "Introduce", "Add", "Third", "New", "Mysterious"}
            names = [p for p in proper if p not in stop]
            new_name = names[0] if names else "Wildcard Challenger"
            new_id = _slugify(new_name)
            existing_ids = {e["id"] for e in entities}
            if new_id in existing_ids:
                new_id = f"{new_id}_twist"

            effects.append(
                {
                    "effect_type": "create_entity",
                    "new_entity": {
                        "id": new_id,
                        "name": new_name,
                        "entity_type": "wildcard_entrant",
                        "description": f"Entered mid-simulation via user twist: {instruction[:200]}",
                        "personality": "Disruptive, bold, and eager to flip the status quo.",
                        "goals": [f"Seize control after arriving: {instruction[:120]}"],
                        "abilities": [
                            {
                                "name": "Game-Changing Strike",
                                "description": "Disrupts the leading faction immediately.",
                                "cost": {"energy": 15},
                                "cooldown_turns": 0,
                                "available": True,
                            }
                        ],
                        "attributes": {"strength": 92, "speed": 90, "durability": 88},
                        "resources": {
                            "energy": {"amount": 100, "min_value": 0, "max_value": 100, "unit": "pts"}
                        },
                        "momentum": 68.0,
                        "status": "active",
                        "status_effects": ["fresh_arrival"],
                        "location": default_loc,
                        "relationships": {
                            e["id"]: {"stance": "hostile", "trust": -40.0, "notes": "Sudden rival."}
                            for e in entities[:3]
                        },
                        "known_information": [f"Just entered the scene: {instruction[:140]}"],
                        "memory": [],
                        "activity_state": "entering",
                        "is_autonomous": True,
                    },
                    "notes": f"Introduced {new_name}",
                }
            )
            summary = f"{new_name} crashes into the simulation with high momentum, shaking up every side."
            return {"summary": summary, "effects": effects, "new_rules": new_rules}

        # Case 2: Mentioning an existing entity -> boost or nerf momentum/resources
        matched_ent = next(
            (e for e in entities if e["name"].lower() in lower or e["id"].lower() in lower),
            None,
        )
        if matched_ent is not None:
            is_negative = any(kw in lower for kw in ("nerf", "weak", "injur", "lose", "bankrupt", "eliminat", "remove"))
            delta = -25.0 if is_negative else 22.0
            effects.append(
                {
                    "effect_type": "modify_attribute",
                    "target_entity_id": matched_ent["id"],
                    "key": "momentum",
                    "numeric_delta": delta,
                    "notes": instruction[:120],
                }
            )
            effects.append(
                {
                    "effect_type": "add_status_effect",
                    "target_entity_id": matched_ent["id"],
                    "value": "destabilised" if is_negative else "supercharged",
                    "notes": "User twist",
                }
            )
            summary = (
                f"{matched_ent['name']} takes a massive hit ({delta:+.0f} momentum) from the twist."
                if is_negative
                else f"{matched_ent['name']} surges ahead ({delta:+.0f} momentum) after the twist!"
            )
            return {"summary": summary, "effects": effects, "new_rules": new_rules}

        # Case 3: World-level twist (virus, gold discovery, storm, policy shock)
        effects.append(
            {
                "effect_type": "modify_world_condition",
                "key": "active_twist",
                "value": instruction[:120],
                "notes": "World condition injected by user",
            }
        )
        if entities:
            target = entities[0]
            is_boost = any(kw in lower for kw in ("gold", "invest", "boom", "discover", "rescue", "ally"))
            effects.append(
                {
                    "effect_type": "modify_attribute",
                    "target_entity_id": target["id"],
                    "key": "momentum",
                    "numeric_delta": 18.0 if is_boost else -14.0,
                    "notes": "World twist impact",
                }
            )
        summary = f"World twist triggered: {instruction[:160]}"
        return {"summary": summary, "effects": effects, "new_rules": new_rules}

    def _summarise_outcome(self, ctx: dict[str, Any]) -> dict[str, Any]:
        """Generate a concise, decisive Aftermath verdict grounded in final momentum & events."""
        entities = ctx.get("entities", [])
        events = ctx.get("events", [])
        total_turns = int(ctx.get("total_turns", 0))

        ranked = sorted(
            entities,
            key=lambda e: (1 if e.get("status") == "active" else 0, float(e.get("momentum", 0.0))),
            reverse=True,
        )
        top = ranked[0] if ranked else None
        runner_up = ranked[1] if len(ranked) > 1 else None

        if top is None:
            winner = "No Clear Winner"
            overall = "The simulation ended before any participant established control."
        elif runner_up and abs(float(top.get("momentum", 0)) - float(runner_up.get("momentum", 0))) < 4.0 and top.get("status") == runner_up.get("status"):
            winner = f"Deadlock ({top['name']} vs {runner_up['name']})"
            overall = (
                f"After {total_turns} turns, {top['name']} ({top['momentum']:.0f}%) and "
                f"{runner_up['name']} ({runner_up['momentum']:.0f}%) ended neck-and-neck with neither side breaking the other."
            )
        else:
            winner = str(top["name"])
            overall = (
                f"{top['name']} came out on top after {total_turns} turns with {top['momentum']:.0f}% momentum"
                + (
                    f", outpacing {runner_up['name']} ({runner_up['momentum']:.0f}%)."
                    if runner_up
                    else "."
                )
            )

        entity_outcomes = [
            {
                "name": str(e["name"]),
                "status": str(e["status"]),
                "summary": f"Finished at {float(e.get('momentum', 0)):.0f}% momentum ({e['status']}).",
            }
            for e in ranked
        ]

        non_init = [ev for ev in events if ev.get("turn", 0) > 0]
        turning_points = [
            f"Turn {ev['turn']}: {ev['title']} — {ev['narration']}"
            for ev in non_init[-4:]
        ]
        interventions = [
            f"Turn {ev['turn']}: {ev['title']}" for ev in events if ev.get("type") == "intervention"
        ]

        return {
            "winner": winner,
            "overall_outcome": overall,
            "entity_outcomes": entity_outcomes,
            "turning_points": turning_points[:4],
            "major_decisions": [f"Turn {ev['turn']}: {ev['title']}" for ev in non_init[:3]],
            "critical_events": interventions or [f"Turn {ev['turn']}: {ev['title']}" for ev in non_init[-2:]],
            "remaining_conflicts": [
                f"{e['name']} remains active at {float(e.get('momentum', 0)):.0f}% momentum."
                for e in ranked[1:3]
                if e.get("status") == "active"
            ],
            "unresolved_objectives": [
                f"{e['name']}: {e['goals'][0]}"
                for e in ranked[:2]
                if e.get("goals")
            ],
            "world_changes": [
                f"{k}: {v}" for k, v in (ctx.get("environmental_conditions") or {}).items()
            ][:4],
        }
