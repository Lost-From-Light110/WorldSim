import { motion } from 'framer-motion'
import { Crown, Flame, Skull, Trophy } from 'lucide-react'
import type { EntityModel } from '../../types/worldsim'

const BAR_GRADIENTS = [
  'from-cyan-400 to-blue-500',
  'from-fuchsia-500 to-rose-500',
  'from-amber-400 to-orange-500',
  'from-emerald-400 to-teal-500',
  'from-violet-400 to-indigo-500',
]

interface WinningChartProps {
  entities: EntityModel[]
  turn: number
  maxTurns: number
  onSelectEntity?: (id: string) => void
}

export function WinningChart({ entities, turn, maxTurns, onSelectEntity }: WinningChartProps) {
  const ranked = [...entities].sort((a, b) => {
    const aActive = a.status === 'active' ? 1 : 0
    const bActive = b.status === 'active' ? 1 : 0
    if (aActive !== bActive) return bActive - aActive
    return (b.momentum ?? 50) - (a.momentum ?? 50)
  })

  const leader = ranked[0]
  const totalMomentum = ranked.reduce((sum, e) => sum + Math.max(0, e.momentum ?? 0), 0) || 1

  return (
    <section className="rounded-2xl border border-indigo-400/25 bg-slate-900/75 p-5 shadow-xl shadow-indigo-950/40 backdrop-blur-md space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-amber-400 to-pink-500 text-slate-950 shadow">
            <Trophy className="h-4 w-4" />
          </span>
          <div>
            <h2 className="text-sm font-bold tracking-tight text-white">
              Live Scoreboard — Who&apos;s Winning?
            </h2>
            <p className="text-[11px] text-slate-400">
              Turn {turn} of {maxTurns} · Bars shift in real time as sides gain or lose ground
            </p>
          </div>
        </div>

        {leader && (
          <div className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/40 bg-amber-400/15 px-3 py-1 text-xs font-semibold text-amber-200">
            <Crown className="h-3.5 w-3.5 text-amber-300" />
            <span>Leading: {leader.name}</span>
          </div>
        )}
      </div>

      {/* Stacked Tug-of-War Bar */}
      <div className="flex h-3.5 w-full overflow-hidden rounded-full bg-slate-800/90 p-0.5 shadow-inner">
        {ranked.map((ent, idx) => {
          const share = (Math.max(0, ent.momentum ?? 0) / totalMomentum) * 100
          const grad = BAR_GRADIENTS[idx % BAR_GRADIENTS.length]
          return (
            <motion.div
              key={ent.id}
              initial={false}
              animate={{ width: `${share}%` }}
              transition={{ type: 'spring', stiffness: 120, damping: 18 }}
              title={`${ent.name}: ${Math.round(ent.momentum ?? 50)}%`}
              className={`h-full bg-gradient-to-r ${grad} first:rounded-l-full last:rounded-r-full`}
            />
          )
        })}
      </div>

      {/* Individual Horizontal Bar Chart */}
      <div className="grid gap-2.5 sm:grid-cols-2">
        {ranked.map((ent, idx) => {
          const score = Math.round(ent.momentum ?? 50)
          const grad = BAR_GRADIENTS[idx % BAR_GRADIENTS.length]
          const isEliminated = ent.status !== 'active'
          return (
            <button
              key={ent.id}
              type="button"
              onClick={() => onSelectEntity?.(ent.id)}
              className="group rounded-xl border border-slate-700/70 bg-slate-950/60 p-3 text-left transition hover:border-cyan-400/50 hover:bg-slate-900/90"
            >
              <div className="flex items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-1.5 font-semibold text-slate-100">
                  {idx === 0 && !isEliminated && <Crown className="h-3.5 w-3.5 text-amber-400" />}
                  {isEliminated && <Skull className="h-3.5 w-3.5 text-rose-400" />}
                  {idx > 0 && !isEliminated && <Flame className="h-3.5 w-3.5 text-cyan-400" />}
                  <span className={isEliminated ? 'line-through text-slate-500' : ''}>
                    {ent.name}
                  </span>
                </div>
                <span className="font-mono-code text-xs font-bold text-white">
                  {isEliminated ? ent.status.toUpperCase() : `${score}%`}
                </span>
              </div>

              <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                <motion.div
                  initial={false}
                  animate={{ width: `${Math.max(4, score)}%` }}
                  transition={{ type: 'spring', stiffness: 110, damping: 18 }}
                  className={`h-full rounded-full bg-gradient-to-r ${
                    isEliminated ? 'from-slate-600 to-slate-700' : grad
                  }`}
                />
              </div>
            </button>
          )
        })}
      </div>
    </section>
  )
}
