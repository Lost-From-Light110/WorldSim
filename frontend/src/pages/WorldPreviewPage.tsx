import { motion } from 'framer-motion'
import {
  AlertTriangle,
  ArrowLeft,
  Loader2,
  Play,
  Plus,
  Shield,
  Sparkles,
  Trash2,
  Users,
} from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useWorldSimStore } from '../stores/useWorldSimStore'
import type { EntityModel, WorldRuleModel } from '../types/worldsim'

export function WorldPreviewPage() {
  const navigate = useNavigate()
  const {
    preview,
    loading,
    error,
    updatePreviewSpec,
    updatePreviewEntity,
    addPreviewEntity,
    removePreviewEntity,
    updatePreviewRule,
    addPreviewRule,
    removePreviewRule,
    commitPreviewAndCreate,
  } = useWorldSimStore()

  const [newRuleName, setNewRuleName] = useState('')
  const [newRuleDesc, setNewRuleDesc] = useState('')

  if (!preview) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-16 text-center">
        <h1 className="text-xl font-semibold text-zinc-100">No World Preview Loaded</h1>
        <p className="mt-2 text-sm text-zinc-400">
          Return to the dashboard and describe a scenario to generate a structured world preview.
        </p>
        <Link
          to="/"
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-400"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Link>
      </main>
    )
  }

  const spec = preview.specification

  const handleAddEntity = () => {
    const idx = spec.entities.length + 1
    const defaultLoc = spec.locations[0]?.id ?? 'central_area'
    const custom: EntityModel = {
      id: `custom_entity_${idx}`,
      name: `New Entity ${idx}`,
      entity_type: 'custom_entity',
      description: 'User-defined participant added during world preview.',
      personality: 'Independent and goal-driven.',
      goals: ['Achieve primary objective'],
      abilities: [
        {
          name: 'Signature Action',
          description: 'Execute a decisive move tailored to this entity.',
          cost: {},
          cooldown_turns: 0,
          available: true,
        },
      ],
      attributes: { style: 'Wildcard' },
      resources: {
        energy: { amount: 100, min_value: 0, max_value: 100, unit: 'pts' },
      },
      momentum: 50,
      status: 'active',
      status_effects: [],
      location: defaultLoc,
      relationships: {},
      known_information: ['Aware of the opening situation.'],
      memory: [],
      activity_state: 'ready',
      is_autonomous: true,
    }
    addPreviewEntity(custom)
  }

  const handleAddRule = (e: React.FormEvent) => {
    e.preventDefault()
    if (!newRuleName.trim() || !newRuleDesc.trim()) return
    const rule: WorldRuleModel = {
      id: `custom_rule_${Date.now()}`,
      name: newRuleName.trim(),
      description: newRuleDesc.trim(),
      rule_type: 'restriction',
      active: true,
      applies_to_action_types: [],
      blocked_abilities: [],
      required_resource: null,
      min_resource_amount: null,
    }
    addPreviewRule(rule)
    setNewRuleName('')
    setNewRuleDesc('')
  }

  const handleStart = async () => {
    const simId = await commitPreviewAndCreate()
    if (simId) {
      navigate(`/simulations/${simId}`)
    }
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="space-y-8"
      >
        {/* Top bar */}
        <div className="flex flex-col gap-4 border-b border-zinc-800 pb-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-xs text-zinc-400 transition hover:text-zinc-200"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Dashboard
            </Link>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight text-zinc-50">
              World Preview &amp; Editor
            </h1>
            <p className="mt-1 text-xs text-zinc-400">
              Inspect and refine entities, attributes, goals, and rules before starting the
              simulation.
            </p>
          </div>

          <button
            type="button"
            onClick={handleStart}
            disabled={loading || spec.entities.length === 0}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-zinc-950 transition hover:bg-emerald-400 disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Initialising World…</span>
              </>
            ) : (
              <>
                <Play className="h-4 w-4 fill-current" />
                <span>Start Simulation</span>
              </>
            )}
          </button>
        </div>

        {error && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
            {error}
          </div>
        )}

        {spec.is_real_world_hypothetical && (
          <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <p>
              <strong>Hypothetical Simulation Notice:</strong> This scenario involves real-world
              economics, organisations, or geopolitics. Outcomes produced by WorldSim are
              hypothetical simulations, not factual predictions.
            </p>
          </div>
        )}

        {/* World Overview */}
        <section className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-4">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
            World Overview
          </h2>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400" htmlFor="world-title">
                Title
              </label>
              <input
                id="world-title"
                type="text"
                value={spec.title}
                onChange={(e) => updatePreviewSpec((s) => ({ ...s, title: e.target.value }))}
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400" htmlFor="world-setting">
                Setting
              </label>
              <input
                id="world-setting"
                type="text"
                value={spec.setting}
                onChange={(e) => updatePreviewSpec((s) => ({ ...s, setting: e.target.value }))}
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-medium text-zinc-400" htmlFor="world-desc">
              Description
            </label>
            <textarea
              id="world-desc"
              rows={2}
              value={spec.description}
              onChange={(e) => updatePreviewSpec((s) => ({ ...s, description: e.target.value }))}
              className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-medium text-zinc-400" htmlFor="starting-conditions">
              Starting Conditions (one per line)
            </label>
            <textarea
              id="starting-conditions"
              rows={3}
              value={spec.starting_conditions.join('\n')}
              onChange={(e) =>
                updatePreviewSpec((s) => ({
                  ...s,
                  starting_conditions: e.target.value
                    .split('\n')
                    .map((line) => line.trim())
                    .filter(Boolean),
                }))
              }
              className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs leading-relaxed text-zinc-200 focus:border-indigo-500 focus:outline-none"
            />
          </div>
        </section>

        {/* Entities */}
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Users className="h-4 w-4 text-indigo-400" />
              <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-200">
                Entities ({spec.entities.length})
              </h2>
            </div>
            <button
              type="button"
              onClick={handleAddEntity}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs font-medium text-zinc-200 transition hover:border-indigo-500/60 hover:text-white"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Entity
            </button>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            {spec.entities.map((ent) => (
              <article
                key={ent.id}
                className="flex flex-col gap-3 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 space-y-1.5">
                    <input
                      type="text"
                      aria-label={`Entity name for ${ent.id}`}
                      value={ent.name}
                      onChange={(e) =>
                        updatePreviewEntity(ent.id, (curr) => ({ ...curr, name: e.target.value }))
                      }
                      className="w-full rounded border border-transparent bg-transparent text-base font-semibold text-zinc-100 hover:border-zinc-700 focus:border-indigo-500 focus:bg-zinc-950 focus:px-2 focus:outline-none"
                    />
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span className="rounded bg-zinc-800 px-2 py-0.5 font-mono-code text-zinc-300">
                        {ent.entity_type}
                      </span>
                      <span className="text-zinc-500">@{ent.location}</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => removePreviewEntity(ent.id)}
                    disabled={spec.entities.length <= 1}
                    title="Remove entity"
                    className="rounded-lg p-1.5 text-zinc-500 transition hover:bg-rose-500/10 hover:text-rose-400 disabled:opacity-30"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <textarea
                  rows={2}
                  aria-label={`Description for ${ent.name}`}
                  value={ent.description}
                  onChange={(e) =>
                    updatePreviewEntity(ent.id, (curr) => ({
                      ...curr,
                      description: e.target.value,
                    }))
                  }
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950/80 px-2.5 py-1.5 text-xs leading-relaxed text-zinc-300 focus:border-indigo-500 focus:outline-none"
                />

                {/* Attributes */}
                {Object.keys(ent.attributes).length > 0 && (
                  <div className="space-y-1.5">
                    <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                      Attributes
                    </p>
                    <div className="grid grid-cols-2 gap-2">
                      {Object.entries(ent.attributes).map(([key, val]) => (
                        <label
                          key={key}
                          className="flex items-center justify-between gap-2 rounded-lg border border-zinc-800/80 bg-zinc-950/70 px-2.5 py-1.5 text-xs"
                        >
                          <span className="truncate text-zinc-400">{key}</span>
                          <input
                            type={typeof val === 'number' ? 'number' : 'text'}
                            value={String(val)}
                            onChange={(e) => {
                              const nextVal =
                                typeof val === 'number' ? Number(e.target.value) : e.target.value
                              updatePreviewEntity(ent.id, (curr) => ({
                                ...curr,
                                attributes: { ...curr.attributes, [key]: nextVal },
                              }))
                            }}
                            className="w-20 rounded bg-zinc-900 px-1.5 py-0.5 text-right font-mono-code text-zinc-100 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                          />
                        </label>
                      ))}
                    </div>
                  </div>
                )}

                {/* Resources */}
                {Object.keys(ent.resources).length > 0 && (
                  <div className="space-y-1.5">
                    <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                      Resources
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(ent.resources).map(([resKey, res]) => (
                        <div
                          key={resKey}
                          className="rounded-lg border border-zinc-800 bg-zinc-950/80 px-2.5 py-1 text-xs"
                        >
                          <span className="text-zinc-400">{resKey}: </span>
                          <span className="font-mono-code font-medium text-emerald-300">
                            {res.amount}
                            {res.unit ? ` ${res.unit}` : ''}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Abilities */}
                <div className="space-y-1.5">
                  <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                    Abilities ({ent.abilities.length})
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {ent.abilities.map((ab) => (
                      <span
                        key={ab.name}
                        title={ab.description}
                        className="rounded-md border border-indigo-500/25 bg-indigo-500/10 px-2 py-0.5 text-xs text-indigo-200"
                      >
                        {ab.name}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Goals */}
                <div className="space-y-1">
                  <label className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                    Goals (one per line)
                  </label>
                  <textarea
                    rows={2}
                    value={ent.goals.join('\n')}
                    onChange={(e) =>
                      updatePreviewEntity(ent.id, (curr) => ({
                        ...curr,
                        goals: e.target.value
                          .split('\n')
                          .map((g) => g.trim())
                          .filter(Boolean),
                      }))
                    }
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950/80 px-2.5 py-1.5 text-xs text-zinc-300 focus:border-indigo-500 focus:outline-none"
                  />
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* World Rules & AI Assumptions */}
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-emerald-400" />
              <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-200">
                World Rules ({spec.world_rules.length})
              </h2>
            </div>

            <div className="space-y-2.5">
              {spec.world_rules.map((rule) => (
                <div
                  key={rule.id}
                  className="flex items-start justify-between gap-3 rounded-lg border border-zinc-800 bg-zinc-950/80 p-3"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={rule.active}
                        onChange={(e) =>
                          updatePreviewRule(rule.id, (r) => ({ ...r, active: e.target.checked }))
                        }
                        className="h-3.5 w-3.5 rounded border-zinc-700"
                      />
                      <span className="text-xs font-semibold text-zinc-100">{rule.name}</span>
                      <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono-code text-[10px] text-zinc-400">
                        {rule.rule_type}
                      </span>
                    </div>
                    <p className="text-xs text-zinc-400">{rule.description}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => removePreviewRule(rule.id)}
                    className="rounded p-1 text-zinc-500 hover:text-rose-400"
                    title="Remove rule"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddRule} className="space-y-2 border-t border-zinc-800 pt-3">
              <p className="text-xs font-medium text-zinc-400">Add Custom Rule</p>
              <input
                type="text"
                placeholder="Rule name (e.g., No Orbital Weapons)"
                value={newRuleName}
                onChange={(e) => setNewRuleName(e.target.value)}
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Rule description…"
                  value={newRuleDesc}
                  onChange={(e) => setNewRuleDesc(e.target.value)}
                  className="flex-1 rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
                />
                <button
                  type="submit"
                  className="rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:bg-zinc-700"
                >
                  Add
                </button>
              </div>
            </form>
          </section>

          <section className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-amber-400" />
              <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-200">
                AI Assumptions ({spec.assumptions.length})
              </h2>
            </div>
            <p className="text-xs text-zinc-400">
              Everything inferred by the Scenario Compiler rather than stated explicitly in your
              prompt:
            </p>
            <ul className="space-y-2">
              {spec.assumptions.map((item, idx) => (
                <li
                  key={idx}
                  className="rounded-lg border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-xs leading-relaxed text-amber-100/90"
                >
                  {item}
                </li>
              ))}
            </ul>

            {spec.likely_mechanics.length > 0 && (
              <div className="border-t border-zinc-800 pt-3">
                <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                  Inferred Mechanics
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {spec.likely_mechanics.map((m) => (
                    <span
                      key={m}
                      className="rounded-full border border-zinc-700 bg-zinc-950 px-2.5 py-0.5 font-mono-code text-[11px] text-zinc-300"
                    >
                      {m}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </section>
        </div>
      </motion.div>
    </main>
  )
}
