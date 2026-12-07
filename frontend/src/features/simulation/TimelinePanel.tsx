import { History, Radio } from 'lucide-react'
import type { SimulationEvent, WorldSnapshot } from '../../types/worldsim'

interface TimelinePanelProps {
  snapshots: WorldSnapshot[]
  events: SimulationEvent[]
  inspectedTurn: number | null
  currentTurn: number
  onSelectTurn: (turn: number | null) => void
}

export function TimelinePanel({
  snapshots,
  events,
  inspectedTurn,
  currentTurn,
  onSelectTurn,
}: TimelinePanelProps) {
  const eventCountByTurn = events.reduce<Record<number, number>>((acc, ev) => {
    acc[ev.turn_number] = (acc[ev.turn_number] ?? 0) + 1
    return acc
  }, {})

  return (
    <div className="rounded-2xl border border-indigo-400/20 bg-slate-900/75 p-4 shadow-lg backdrop-blur-md space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-300">
          <History className="h-4 w-4" />
          Timeline
        </div>
        {inspectedTurn !== null && (
          <button
            type="button"
            onClick={() => onSelectTurn(null)}
            className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300 hover:bg-emerald-500/30"
          >
            <Radio className="h-2.5 w-2.5" />
            Live
          </button>
        )}
      </div>

      <div className="max-h-80 space-y-1.5 overflow-y-auto pr-1">
        {[...snapshots].reverse().map((snap) => {
          const isSelected =
            inspectedTurn === snap.turn_number ||
            (inspectedTurn === null && snap.turn_number === currentTurn)
          const count = eventCountByTurn[snap.turn_number] ?? 0
          return (
            <button
              key={snap.id}
              type="button"
              onClick={() =>
                onSelectTurn(snap.turn_number === currentTurn ? null : snap.turn_number)
              }
              className={`flex w-full items-center justify-between rounded-xl border px-3 py-2 text-left text-xs transition ${
                isSelected
                  ? 'border-cyan-400/70 bg-cyan-500/20 font-bold text-white'
                  : 'border-slate-800 bg-slate-950/60 text-slate-400 hover:border-indigo-400/50 hover:text-slate-200'
              }`}
            >
              <span className="font-mono-code">
                T{snap.turn_number}
                {snap.turn_number === currentTurn ? ' · Live' : ''}
              </span>
              <span className="text-[11px] text-slate-400">{count}</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}
