import { motion } from 'framer-motion'
import {
  AlertTriangle,
  ArrowLeft,
  Download,
  FileJson,
  Loader2,
  RotateCcw,
  Sparkles,
  Trophy,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { WinningChart } from '../features/simulation/WinningChart'
import { api } from '../services/api'
import { useWorldSimStore } from '../stores/useWorldSimStore'
import type { AftermathReport } from '../types/worldsim'

export function AftermathPage() {
  const { id } = useParams<{ id: string }>()
  const { activeSimulation, loadSimulation } = useWorldSimStore()
  const [report, setReport] = useState<AftermathReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    let cancelled = false
    Promise.all([loadSimulation(id), api.getResults(id)])
      .then(([, res]) => {
        if (!cancelled) {
          setReport(res)
          setError(null)
          setLoading(false)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load aftermath report')
          setLoading(false)
        }
      })
    return () => {
      cancelled = true
    }
  }, [id, loadSimulation])

  if (loading) {
    return (
      <main className="flex min-h-[60vh] items-center justify-center">
        <div className="flex items-center gap-2 text-sm text-cyan-300">
          <Loader2 className="h-5 w-5 animate-spin" />
          Compiling Final Verdict…
        </div>
      </main>
    )
  }

  if (error || !report) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-16 text-center">
        <p className="text-sm text-rose-300">{error ?? 'Report not found.'}</p>
        <Link
          to="/"
          className="mt-4 inline-flex items-center gap-2 rounded-xl border border-slate-700 px-4 py-2 text-xs text-slate-200 hover:bg-slate-800"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Dashboard
        </Link>
      </main>
    )
  }

  const entities = activeSimulation ? Object.values(activeSimulation.world_state.entities) : []

  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to={`/simulations/${report.simulation_id}`}
          className="inline-flex items-center gap-1.5 text-xs text-slate-300 hover:text-cyan-300"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Event Timeline
        </Link>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href={`/api/simulations/${report.simulation_id}/export?format=markdown`}
            download
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-400"
          >
            <Download className="h-3.5 w-3.5 text-cyan-400" />
            Export Markdown
          </a>
          <a
            href={`/api/simulations/${report.simulation_id}/export?format=json`}
            download
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-fuchsia-400"
          >
            <FileJson className="h-3.5 w-3.5 text-fuchsia-400" />
            Export JSON
          </a>
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-cyan-400 to-fuchsia-500 px-4 py-1.5 text-xs font-bold text-slate-950 hover:brightness-110"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            New Simulation
          </Link>
        </div>
      </div>

      {/* Hero Verdict Trophy Card */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-3xl border border-amber-400/40 bg-gradient-to-br from-indigo-950/90 via-slate-900/90 to-fuchsia-950/80 p-6 shadow-2xl sm:p-8 space-y-4"
      >
        <div className="flex items-center gap-3">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-amber-300 to-orange-500 text-slate-950 shadow-lg shadow-amber-500/30">
            <Trophy className="h-6 w-6" />
          </span>
          <div>
            <p className="font-mono-code text-xs font-bold uppercase tracking-widest text-amber-300">
              Final Verdict · {report.total_turns} Turns
            </p>
            <h1 className="text-2xl font-extrabold text-white sm:text-3xl">{report.winner}</h1>
          </div>
        </div>

        <p className="text-base leading-relaxed text-slate-100">{report.overall_outcome}</p>

        {report.is_real_world_hypothetical && (
          <div className="flex items-center gap-2 rounded-xl border border-amber-400/30 bg-amber-400/10 px-3 py-2 text-xs text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>Hypothetical AI simulation — for exploration and fun, not factual prediction.</span>
          </div>
        )}
      </motion.section>

      {/* Final Scoreboard Bar Chart */}
      {entities.length > 0 && activeSimulation && (
        <WinningChart
          entities={entities}
          turn={report.total_turns}
          maxTurns={activeSimulation.settings.max_turns}
        />
      )}

      {/* Turning Points & Final Standings */}
      <div className="grid gap-5 md:grid-cols-2">
        <section className="rounded-2xl border border-indigo-400/25 bg-slate-900/75 p-5 space-y-3">
          <h2 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-300">
            <Sparkles className="h-4 w-4" />
            Key Turning Points
          </h2>
          <ul className="space-y-2 text-xs leading-relaxed text-slate-200">
            {report.turning_points.map((tp, idx) => (
              <li
                key={idx}
                className="rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2"
              >
                {tp}
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-2xl border border-indigo-400/25 bg-slate-900/75 p-5 space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-fuchsia-300">
            Final Cast Outcomes
          </h2>
          <ul className="space-y-2 text-xs">
            {report.entity_outcomes.map((eo, idx) => (
              <li
                key={idx}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2"
              >
                <div>
                  <p className="font-bold text-white">{eo.name}</p>
                  <p className="text-slate-400">{eo.summary}</p>
                </div>
                <span className="rounded-full bg-slate-800 px-2 py-0.5 font-mono-code text-[10px] capitalize text-cyan-200">
                  {eo.status}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </main>
  )
}
