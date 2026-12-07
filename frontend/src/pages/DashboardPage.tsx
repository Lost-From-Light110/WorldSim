import { motion } from 'framer-motion'
import { ArrowRight, Clock, Layers, Loader2, Sparkles, Trash2, Users, Zap } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useWorldSimStore } from '../stores/useWorldSimStore'

const SAMPLE_PROMPTS = [
  {
    label: '🚀 Elon vs Jensen Swap',
    accent: 'from-cyan-500/20 to-blue-500/10 border-cyan-400/30 hover:border-cyan-300',
    prompt:
      'Elon Musk and Jensen Huang swap companies for a year to see who earns more money and dominates AI hardware.',
  },
  {
    label: '⚡ Cross-Universe Combat',
    accent: 'from-rose-500/20 to-orange-500/10 border-rose-400/30 hover:border-rose-300',
    prompt:
      'Goku and Saitama enter the Naruto universe during the Fourth Great Ninja War. Both retain their original abilities. Naruto initially mistakes them for enemies.',
  },
  {
    label: '👑 Medieval Kingdom War',
    accent: 'from-amber-500/20 to-yellow-500/10 border-amber-400/30 hover:border-amber-300',
    prompt:
      'Two medieval kingdoms with different military strengths, resources and political objectives enter a war over a fertile border valley.',
  },
  {
    label: '🪐 Mars Colony Survival',
    accent: 'from-emerald-500/20 to-teal-500/10 border-emerald-400/30 hover:border-emerald-300',
    prompt:
      'Ten people are stranded on Mars with limited supplies and no immediate means of communication after a dust storm damages their solar array.',
  },
]

const STATUS_BADGE: Record<string, string> = {
  ready: 'border-cyan-400/40 bg-cyan-500/15 text-cyan-200',
  running: 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200',
  paused: 'border-amber-400/40 bg-amber-500/15 text-amber-200',
  completed: 'border-fuchsia-400/40 bg-fuchsia-500/15 text-fuchsia-200',
  stopped: 'border-slate-600 bg-slate-800 text-slate-300',
  error: 'border-rose-400/40 bg-rose-500/15 text-rose-200',
}

export function DashboardPage() {
  const [prompt, setPrompt] = useState('')
  const [confirmClearAll, setConfirmClearAll] = useState(false)
  const navigate = useNavigate()
  const {
    simulations,
    loading,
    error,
    clearError,
    fetchSimulations,
    generatePreview,
    deleteSimulation,
    clearAllSimulations,
  } = useWorldSimStore()

  useEffect(() => {
    void fetchSimulations()
  }, [fetchSimulations])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (prompt.trim().length < 5 || loading) return
    const ok = await generatePreview(prompt.trim())
    if (ok) {
      navigate('/preview')
    }
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <motion.section
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="space-y-6"
      >
        <div className="space-y-2.5">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-400/30 bg-cyan-400/10 px-3 py-1 text-xs font-semibold text-cyan-300">
            <Zap className="h-3.5 w-3.5" />
            AI What-If Sandbox
          </span>
          <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-5xl">
            Throw any wild idea in.{' '}
            <span className="bg-gradient-to-r from-cyan-300 via-fuchsia-300 to-amber-300 bg-clip-text text-transparent">
              See who wins.
            </span>
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-slate-300">
            Type literally anything — billionaires swapping companies, anime crossovers, stranded
            astronauts, or medieval wars. Watch live momentum bars, drop plot twists mid-run, and
            get a decisive final verdict.
          </p>
        </div>

        <form
          onSubmit={handleGenerate}
          className="rounded-2xl border border-indigo-400/30 bg-slate-900/75 p-4 shadow-2xl shadow-indigo-950/50 backdrop-blur-md sm:p-5"
        >
          <label htmlFor="scenario-prompt" className="sr-only">
            Scenario description
          </label>
          <textarea
            id="scenario-prompt"
            rows={3}
            value={prompt}
            onChange={(e) => {
              if (error) clearError()
              setPrompt(e.target.value)
            }}
            placeholder="Describe a world, conflict, experiment or situation you want to simulate..."
            className="w-full rounded-xl border border-slate-700/80 bg-slate-950/85 px-4 py-3 text-base leading-relaxed text-white placeholder:text-slate-400 focus:border-cyan-400 focus:outline-none focus:ring-2 focus:ring-cyan-400/25"
          />

          {error && (
            <p className="mt-2.5 rounded-xl border border-rose-400/40 bg-rose-500/15 px-3 py-2 text-sm text-rose-200">
              {error}
            </p>
          )}

          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <span className="text-xs text-slate-400">
              Short turns · Live winning-side chart · Drop twists anytime
            </span>
            <button
              type="submit"
              disabled={loading || prompt.trim().length < 5}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-400 via-indigo-500 to-fuchsia-500 px-6 py-2.5 text-sm font-bold text-white shadow-lg shadow-indigo-500/30 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Building World…</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  <span>Generate World</span>
                </>
              )}
            </button>
          </div>
        </form>

        <div className="space-y-2.5">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Try a quick idea (or invent your own above)
          </p>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {SAMPLE_PROMPTS.map((item) => (
              <button
                key={item.label}
                type="button"
                onClick={() => setPrompt(item.prompt)}
                className={`group rounded-xl border bg-gradient-to-br p-3.5 text-left transition ${item.accent}`}
              >
                <div className="flex items-center justify-between text-xs font-bold text-white">
                  <span>{item.label}</span>
                  <ArrowRight className="h-3.5 w-3.5 opacity-60 transition group-hover:translate-x-0.5 group-hover:opacity-100" />
                </div>
                <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-300">
                  {item.prompt}
                </p>
              </button>
            ))}
          </div>
        </div>
      </motion.section>

      <section className="mt-12 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-indigo-400/20 pb-3">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-200">
              Recent Simulations
            </h2>
            <span className="font-mono-code text-xs text-slate-400">
              {simulations.length} saved
            </span>
          </div>

          {simulations.length > 0 && (
            <div className="flex items-center gap-2">
              {confirmClearAll ? (
                <>
                  <span className="text-xs text-rose-200">Delete all {simulations.length}?</span>
                  <button
                    type="button"
                    onClick={async () => {
                      await clearAllSimulations()
                      setConfirmClearAll(false)
                    }}
                    className="rounded-lg bg-rose-500 px-2.5 py-1 text-xs font-bold text-white hover:bg-rose-400"
                  >
                    Yes, Clear All
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmClearAll(false)}
                    className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-800"
                  >
                    Cancel
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  onClick={() => setConfirmClearAll(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2.5 py-1 text-xs font-medium text-rose-300 transition hover:bg-rose-500/20"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Clear All
                </button>
              )}
            </div>
          )}
        </div>

        {simulations.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-700 bg-slate-900/40 px-6 py-10 text-center">
            <p className="text-sm text-slate-400">
              No simulations saved yet. Drop any wild idea above to kick off your first world!
            </p>
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {simulations.map((sim) => (
              <Link
                key={sim.id}
                to={
                  sim.status === 'completed' || sim.status === 'stopped'
                    ? `/simulations/${sim.id}/aftermath`
                    : `/simulations/${sim.id}`
                }
                className="group flex flex-col justify-between rounded-2xl border border-slate-700/80 bg-slate-900/65 p-4 transition hover:border-cyan-400/50 hover:bg-slate-900"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-base font-bold text-white group-hover:text-cyan-300">
                      {sim.title}
                    </h3>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                          STATUS_BADGE[sim.status] ?? STATUS_BADGE.ready
                        }`}
                      >
                        {sim.status}
                      </span>
                      <button
                        type="button"
                        aria-label={`Delete ${sim.title}`}
                        title="Delete simulation"
                        onClick={(e) => {
                          e.preventDefault()
                          e.stopPropagation()
                          void deleteSimulation(sim.id)
                        }}
                        className="rounded-lg p-1 text-slate-500 transition hover:bg-rose-500/20 hover:text-rose-300"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                  <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-slate-300">
                    {sim.description}
                  </p>
                </div>

                <div className="mt-4 flex items-center gap-4 border-t border-slate-800 pt-3 text-xs text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <Layers className="h-3.5 w-3.5 text-cyan-400" />
                    Turn {sim.current_turn}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Users className="h-3.5 w-3.5 text-fuchsia-400" />
                    {sim.entity_count} cast
                  </span>
                  <span className="ml-auto inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" />
                    {new Date(sim.updated_at).toLocaleDateString()}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </main>
  )
}
