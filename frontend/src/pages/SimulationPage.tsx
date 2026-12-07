import {
  ArrowLeft,
  FastForward,
  Loader2,
  Pause,
  Play,
  Radio,
  Square,
  StepForward,
  Trophy,
  Zap,
} from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { AgentProfilePanel } from '../features/simulation/AgentProfilePanel'
import { EventCard } from '../features/simulation/EventCard'
import { InterventionModal } from '../features/simulation/InterventionModal'
import { TimelinePanel } from '../features/simulation/TimelinePanel'
import { WinningChart } from '../features/simulation/WinningChart'
import { useWorldSimStore } from '../stores/useWorldSimStore'

const SPEED_OPTIONS = [
  { label: 'Turbo (1s)', value: 1.0 },
  { label: 'Normal (2s)', value: 2.0 },
  { label: 'Chill (4s)', value: 4.0 },
]

export function SimulationPage() {
  const { id } = useParams<{ id: string }>()
  const {
    activeSimulation,
    activeEvents,
    activeSnapshots,
    inspectedTurn,
    isProcessingTurn,
    processingTurnNumber,
    wsConnected,
    loading,
    error,
    clearError,
    loadSimulation,
    connectSocket,
    disconnectSocket,
    stepTurn,
    startAuto,
    pauseAuto,
    resumeAuto,
    stopSimulation,
    updateSpeed,
    setInspectedTurn,
  } = useWorldSimStore()

  const [selectedEntityId, setSelectedEntityId] = useState<string | null>(null)
  const [twistOpen, setTwistOpen] = useState(false)

  useEffect(() => {
    if (!id) return
    void loadSimulation(id)
    connectSocket(id)
    return () => {
      disconnectSocket()
    }
  }, [id, loadSimulation, connectSocket, disconnectSocket])

  const displayedState = useMemo(() => {
    if (!activeSimulation) return null
    if (inspectedTurn !== null) {
      const snap = activeSnapshots.find((s) => s.turn_number === inspectedTurn)
      if (snap) return snap.world_state
    }
    return activeSimulation.world_state
  }, [activeSimulation, activeSnapshots, inspectedTurn])

  const displayedEvents = useMemo(() => {
    if (inspectedTurn === null) return [...activeEvents].reverse()
    return activeEvents.filter((e) => e.turn_number === inspectedTurn).reverse()
  }, [activeEvents, inspectedTurn])

  const entityNames = useMemo(() => {
    if (!displayedState) return {}
    return Object.fromEntries(
      Object.values(displayedState.entities).map((e) => [e.id, e.name]),
    )
  }, [displayedState])

  if (loading && !activeSimulation) {
    return (
      <main className="flex min-h-[60vh] items-center justify-center">
        <div className="flex items-center gap-2 text-sm text-cyan-300">
          <Loader2 className="h-4 w-4 animate-spin" />
          Loading simulation…
        </div>
      </main>
    )
  }

  if (!activeSimulation || !displayedState) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-16 text-center">
        <p className="text-sm text-rose-300">{error ?? 'Simulation not found.'}</p>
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

  const isRunning = activeSimulation.status === 'running'
  const isFinished =
    activeSimulation.status === 'stopped' || activeSimulation.status === 'completed'
  const entities = Object.values(displayedState.entities)

  const handleOpenTwist = async () => {
    if (isRunning) {
      await pauseAuto(activeSimulation.id)
    }
    setTwistOpen(true)
  }

  return (
    <main className="mx-auto max-w-[1400px] px-4 py-6 sm:px-6 space-y-6">
      {/* Top Bar + Controls */}
      <div className="flex flex-col gap-4 border-b border-indigo-400/20 pb-5 lg:flex-row lg:items-center lg:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-3 text-xs text-slate-400">
            <Link to="/" className="inline-flex items-center gap-1 hover:text-cyan-300">
              <ArrowLeft className="h-3.5 w-3.5" />
              Dashboard
            </Link>
            <span>·</span>
            <span
              className={`inline-flex items-center gap-1 font-medium ${
                wsConnected ? 'text-emerald-300' : 'text-slate-500'
              }`}
            >
              <Radio className="h-3 w-3" />
              {wsConnected ? 'Live' : 'Connecting'}
            </span>
          </div>
          <h1 className="text-2xl font-extrabold tracking-tight text-white">
            {activeSimulation.title}
          </h1>
        </div>

        {/* Hybrid Controls */}
        <div className="flex flex-wrap items-center gap-2">
          {!isFinished && (
            <>
              {isRunning ? (
                <button
                  type="button"
                  onClick={() => void pauseAuto(activeSimulation.id)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-amber-400 px-4 py-2 text-xs font-bold text-slate-950 transition hover:bg-amber-300"
                >
                  <Pause className="h-3.5 w-3.5 fill-current" />
                  Pause
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() =>
                    void (activeSimulation.status === 'paused'
                      ? resumeAuto(activeSimulation.id)
                      : startAuto(activeSimulation.id))
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-emerald-400 to-cyan-400 px-4 py-2 text-xs font-bold text-slate-950 shadow-md shadow-emerald-500/20 transition hover:brightness-110"
                >
                  <Play className="h-3.5 w-3.5 fill-current" />
                  {activeSimulation.status === 'paused' ? 'Resume' : 'Auto-Play'}
                </button>
              )}

              <button
                type="button"
                disabled={isRunning || isProcessingTurn}
                onClick={() => void stepTurn(activeSimulation.id)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-400/40 bg-indigo-500/20 px-4 py-2 text-xs font-bold text-white transition hover:bg-indigo-500/35 disabled:cursor-not-allowed disabled:opacity-45"
              >
                {isProcessingTurn ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <StepForward className="h-3.5 w-3.5" />
                )}
                Next Turn
              </button>

              <button
                type="button"
                onClick={() => void handleOpenTwist()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-400 to-pink-500 px-4 py-2 text-xs font-bold text-slate-950 shadow-md shadow-pink-500/20 transition hover:brightness-110"
              >
                <Zap className="h-3.5 w-3.5" />
                Inject Twist
              </button>

              <label className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-2.5 py-2 text-xs text-slate-300">
                <FastForward className="h-3.5 w-3.5 text-cyan-400" />
                <select
                  aria-label="Simulation speed"
                  value={activeSimulation.settings.speed_seconds}
                  onChange={(e) =>
                    void updateSpeed(activeSimulation.id, Number(e.target.value))
                  }
                  className="bg-transparent text-xs text-white focus:outline-none"
                >
                  {SPEED_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value} className="bg-slate-900 text-white">
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>

              <button
                type="button"
                onClick={() => void stopSimulation(activeSimulation.id)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-400/40 bg-rose-500/15 px-3 py-2 text-xs font-semibold text-rose-200 transition hover:bg-rose-500/25"
              >
                <Square className="h-3 w-3 fill-current" />
                End &amp; Verdict
              </button>
            </>
          )}

          {isFinished && (
            <Link
              to={`/simulations/${activeSimulation.id}/aftermath`}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 via-pink-500 to-fuchsia-500 px-5 py-2.5 text-xs font-extrabold text-slate-950 shadow-lg shadow-pink-500/30 hover:brightness-110"
            >
              <Trophy className="h-4 w-4" />
              View Final Verdict
            </Link>
          )}
        </div>
      </div>

      {isFinished && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-400/40 bg-gradient-to-r from-amber-500/15 via-pink-500/15 to-indigo-500/15 px-5 py-3.5">
          <div className="flex items-center gap-2.5 text-sm font-semibold text-white">
            <Trophy className="h-5 w-5 text-amber-300" />
            <span>
              Simulation finished on Turn {activeSimulation.current_turn}! Ready for the final
              verdict.
            </span>
          </div>
          <Link
            to={`/simulations/${activeSimulation.id}/aftermath`}
            className="rounded-xl bg-amber-400 px-4 py-1.5 text-xs font-bold text-slate-950 hover:bg-amber-300"
          >
            See Who Won →
          </Link>
        </div>
      )}

      {error && (
        <div className="flex items-center justify-between rounded-xl border border-rose-400/40 bg-rose-500/15 px-4 py-3 text-xs text-rose-200">
          <span>{error}</span>
          <button type="button" onClick={clearError} className="underline hover:text-white">
            Dismiss
          </button>
        </div>
      )}

      {/* LIVE WINNING-SIDE BAR CHART */}
      <WinningChart
        entities={entities}
        turn={displayedState.turn}
        maxTurns={activeSimulation.settings.max_turns}
        onSelectEntity={setSelectedEntityId}
      />

      {/* Three-Part Layout: Timeline | Compact Pictorial Feed | Cast Inspector */}
      <div className="grid gap-6 xl:grid-cols-12">
        <aside className="xl:col-span-2">
          <TimelinePanel
            snapshots={activeSnapshots}
            events={activeEvents}
            inspectedTurn={inspectedTurn}
            currentTurn={activeSimulation.current_turn}
            onSelectTurn={setInspectedTurn}
          />
        </aside>

        <section className="space-y-3 xl:col-span-6">
          {inspectedTurn !== null && (
            <div className="flex items-center justify-between rounded-xl border border-cyan-400/35 bg-cyan-500/15 px-4 py-2.5 text-xs text-cyan-100">
              <span>
                Rewinding to <strong>Turn {inspectedTurn}</strong> snapshot.
              </span>
              <button
                type="button"
                onClick={() => setInspectedTurn(null)}
                className="font-bold underline hover:text-white"
              >
                Back to Live
              </button>
            </div>
          )}

          {isProcessingTurn && (
            <div className="flex items-center gap-3 rounded-2xl border border-cyan-400/35 bg-cyan-500/15 px-4 py-3 text-xs font-medium text-cyan-100">
              <Loader2 className="h-4 w-4 animate-spin text-cyan-300" />
              <span>
                Simulating <strong>Turn {processingTurnNumber ?? activeSimulation.current_turn + 1}</strong>…
              </span>
            </div>
          )}

          <div className="space-y-3">
            {displayedEvents.map((ev) => (
              <EventCard
                key={ev.id}
                event={ev}
                entityNames={entityNames}
                onInspectEntity={setSelectedEntityId}
              />
            ))}
          </div>
        </section>

        <aside className="xl:col-span-4">
          <AgentProfilePanel
            entities={entities}
            selectedEntityId={selectedEntityId}
            onSelectEntity={setSelectedEntityId}
            entityNames={entityNames}
          />
        </aside>
      </div>

      <InterventionModal
        simulationId={activeSimulation.id}
        open={twistOpen}
        onClose={() => setTwistOpen(false)}
        onApplied={async () => {
          await loadSimulation(activeSimulation.id)
        }}
      />
    </main>
  )
}
