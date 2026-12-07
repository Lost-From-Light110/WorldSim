export type AttributeValue = number | string | boolean

export interface AbilityModel {
  name: string
  description: string
  cost: Record<string, number>
  cooldown_turns: number
  available: boolean
}

export interface ResourceValue {
  amount: number
  min_value: number
  max_value: number | null
  unit: string
}

export interface RelationshipModel {
  stance: 'allied' | 'friendly' | 'neutral' | 'suspicious' | 'hostile' | 'rival'
  trust: number
  notes: string
}

export interface MemoryEntry {
  turn: number
  summary: string
  importance: 'low' | 'medium' | 'high'
}

export interface EntityModel {
  id: string
  name: string
  entity_type: string
  description: string
  personality: string
  goals: string[]
  abilities: AbilityModel[]
  attributes: Record<string, AttributeValue>
  resources: Record<string, ResourceValue>
  momentum: number
  status: 'active' | 'incapacitated' | 'eliminated' | 'inactive'
  status_effects: string[]
  location: string
  relationships: Record<string, RelationshipModel>
  known_information: string[]
  memory: MemoryEntry[]
  activity_state: string
  is_autonomous: boolean
}

export interface LocationModel {
  id: string
  name: string
  description: string
  conditions: string[]
}

export interface WorldRuleModel {
  id: string
  name: string
  description: string
  rule_type: 'restriction' | 'condition' | 'mechanic' | 'invariant'
  active: boolean
  applies_to_action_types: string[]
  blocked_abilities: string[]
  required_resource: string | null
  min_resource_amount: number | null
}

export interface WorldSpecification {
  title: string
  description: string
  setting: string
  starting_conditions: string[]
  entities: EntityModel[]
  locations: LocationModel[]
  world_rules: WorldRuleModel[]
  environmental_conditions: Record<string, AttributeValue>
  likely_mechanics: string[]
  assumptions: string[]
  is_real_world_hypothetical: boolean
}

export interface WorldState {
  turn: number
  title: string
  setting: string
  environmental_conditions: Record<string, AttributeValue>
  locations: Record<string, LocationModel>
  entities: Record<string, EntityModel>
  world_rules: WorldRuleModel[]
  active_objectives: string[]
  recent_event_summaries: string[]
}

export interface WorldPreviewResponse {
  prompt: string
  specification: WorldSpecification
  provider_used: string
}

export type SimulationStatus =
  | 'draft'
  | 'ready'
  | 'running'
  | 'paused'
  | 'completed'
  | 'stopped'
  | 'error'

export interface SimulationSummary {
  id: string
  title: string
  description: string
  status: SimulationStatus
  current_turn: number
  entity_count: number
  seed: number
  created_at: string
  updated_at: string
}

export interface SimulationSettings {
  speed_seconds: number
  max_turns: number
}

export interface SimulationDetail {
  id: string
  title: string
  description: string
  prompt: string
  status: SimulationStatus
  current_turn: number
  seed: number
  settings: SimulationSettings
  specification: WorldSpecification
  world_state: WorldState
  created_at: string
  updated_at: string
}

export type EventCategory =
  | 'action'
  | 'combat'
  | 'decision'
  | 'discovery'
  | 'diplomacy'
  | 'intervention'
  | 'consequence'
  | 'world'

export interface SimulationEvent {
  id: string
  simulation_id: string
  turn_number: number
  sequence_number: number
  event_type: EventCategory
  title: string
  narration: string
  involved_entities: string[]
  action_data: Record<string, unknown>
  outcome: string
  applied_effects: Record<string, unknown>[]
  related_events: string[]
  created_at: string
}

export interface HealthStatus {
  status: 'ok'
  app: string
  version: string
  llm_provider: string
  llm_configured: boolean
}

export interface WorldSnapshot {
  id: string
  simulation_id: string
  turn_number: number
  world_state: WorldState
  created_at: string
}

export interface EffectModel {
  effect_type: string
  target_entity_id?: string | null
  secondary_entity_id?: string | null
  key?: string | null
  numeric_delta?: number | null
  value?: AttributeValue | null
  stance?: string | null
  notes?: string
  new_entity?: EntityModel | null
}

export interface InterventionPreview {
  instruction: string
  summary: string
  effects: EffectModel[]
  new_rules: WorldRuleModel[]
  warnings: string[]
  is_valid: boolean
}

export interface AftermathReport {
  simulation_id: string
  title: string
  total_turns: number
  winner: string
  overall_outcome: string
  entity_outcomes: { name: string; status: string; summary: string }[]
  turning_points: string[]
  major_decisions: string[]
  critical_events: string[]
  remaining_conflicts: string[]
  unresolved_objectives: string[]
  world_changes: string[]
  is_real_world_hypothetical: boolean
}
