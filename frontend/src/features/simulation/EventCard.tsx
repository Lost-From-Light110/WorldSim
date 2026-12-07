import { motion } from 'framer-motion'
import {
  ChevronDown,
  ChevronUp,
  Compass,
  Handshake,
  ShieldAlert,
  Sparkles,
  Swords,
  TrendingDown,
  TrendingUp,
  Zap,
} from 'lucide-react'
import { useState } from 'react'
import type { EventCategory, SimulationEvent } from '../../types/worldsim'

const CATEGORY_STYLE: Record<
  EventCategory,
  { border: string; badge: string; iconBg: string; label: string; icon: typeof Zap }
> = {
  combat: {
    border: 'border-rose-500/35',
    badge: 'bg-rose-500/20 text-rose-200',
    iconBg: 'from-rose-500 to-orange-500',
    label: 'Clash',
    icon: Swords,
  },
  diplomacy: {
    border: 'border-sky-400/35',
    badge: 'bg-sky-500/20 text-sky-200',
    iconBg: 'from-sky-400 to-cyan-500',
    label: 'Deal',
    icon: Handshake,
  },
  decision: {
    border: 'border-indigo-400/35',
    badge: 'bg-indigo-500/20 text-indigo-200',
    iconBg: 'from-indigo-500 to-violet-500',
    label: 'Move',
    icon: Compass,
  },
  discovery: {
    border: 'border-emerald-400/35',
    badge: 'bg-emerald-500/20 text-emerald-200',
    iconBg: 'from-emerald-400 to-teal-500',
    label: 'Breakthrough',
    icon: Sparkles,
  },
  intervention: {
    border: 'border-amber-400/60',
    badge: 'bg-amber-400/25 text-amber-200',
    iconBg: 'from-amber-400 to-pink-500',
    label: 'Plot Twist',
    icon: Zap,
  },
  consequence: {
    border: 'border-orange-400/35',
    badge: 'bg-orange-500/20 text-orange-200',
    iconBg: 'from-orange-400 to-rose-500',
    label: 'Blocked',
    icon: ShieldAlert,
  },
  action: {
    border: 'border-fuchsia-400/35',
    badge: 'bg-fuchsia-500/20 text-fuchsia-200',
    iconBg: 'from-fuchsia-500 to-purple-500',
    label: 'Action',
    icon: Zap,
  },
  world: {
    border: 'border-cyan-400/30',
    badge: 'bg-cyan-500/15 text-cyan-200',
    iconBg: 'from-cyan-400 to-indigo-500',
    label: 'Kickoff',
    icon: Compass,
  },
}

interface EventCardProps {
  event: SimulationEvent
  entityNames: Record<string, string>
  onInspectEntity?: (entityId: string) => void
}

export function EventCard({ event, entityNames, onInspectEntity }: EventCardProps) {
  const [expanded, setExpanded] = useState(false)
  const style = CATEGORY_STYLE[event.event_type] ?? CATEGORY_STYLE.action
  const Icon = style.icon
  const factors = Array.isArray(event.action_data?.factors)
    ? (event.action_data.factors as string[])
    : []

  // Build crisp pictorial delta chips visible right on the card!
  const visualChips = event.applied_effects.slice(0, 4).map((eff, idx) => {
    const et = String(eff.effect_type)
    const targetName = eff.target_entity_id
      ? entityNames[String(eff.target_entity_id)] ?? String(eff.target_entity_id)
      : ''
    const delta =
      eff.numeric_delta !== null && eff.numeric_delta !== undefined
        ? Number(eff.numeric_delta)
        : null

    if (et === 'modify_attribute' && eff.key === 'momentum' && delta !== null) {
      const positive = delta >= 0
      return (
        <span
          key={idx}
          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
            positive
              ? 'bg-emerald-500/20 text-emerald-200'
              : 'bg-rose-500/20 text-rose-200'
          }`}
        >
          {positive ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
          {targetName} {positive ? '+' : ''}
          {Math.round(delta)}%
        </span>
      )
    }

    if (et === 'consume_resource' && eff.key && delta !== null) {
      return (
        <span
          key={idx}
          className="inline-flex items-center gap-1 rounded-full bg-slate-800 px-2.5 py-0.5 font-mono-code text-[11px] text-cyan-200"
        >
          {targetName.split(' ')[0]} {String(eff.key)} {delta >= 0 ? '+' : ''}
          {delta}
        </span>
      )
    }

    if (et === 'add_status_effect' && eff.value) {
      return (
        <span
          key={idx}
          className="inline-flex items-center gap-1 rounded-full bg-amber-500/20 px-2.5 py-0.5 text-[11px] font-medium text-amber-200"
        >
          ⚡ {targetName}: {String(eff.value)}
        </span>
      )
    }

    if (et === 'create_entity' && eff.new_entity) {
      const ne = eff.new_entity as { name?: string }
      return (
        <span
          key={idx}
          className="inline-flex items-center gap-1 rounded-full bg-fuchsia-500/25 px-2.5 py-0.5 text-[11px] font-semibold text-fuchsia-200"
        >
          ✨ Entered: {ne.name ?? 'Newcomer'}
        </span>
      )
    }

    if (et === 'change_relationship' && eff.stance) {
      return (
        <span
          key={idx}
          className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2.5 py-0.5 text-[11px] text-sky-200"
        >
          🤝 {targetName} → {String(eff.stance)}
        </span>
      )
    }

    return null
  })

  return (
    <motion.article
      initial={{ opacity: 0, y: 8, scale: 0.99 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.18 }}
      className={`rounded-2xl border ${style.border} bg-slate-900/75 p-4 shadow-lg shadow-slate-950/40 backdrop-blur-md`}
    >
      <div className="flex items-start gap-3">
        <span
          className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${style.iconBg} text-white shadow`}
        >
          <Icon className="h-4 w-4" />
        </span>

        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="font-mono-code text-[11px] font-semibold text-slate-400">
                T{event.turn_number}
              </span>
              <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${style.badge}`}>
                {style.label}
              </span>
              <h3 className="text-sm font-bold text-white">{event.title}</h3>
            </div>

            {factors.length > 0 && (
              <button
                type="button"
                onClick={() => setExpanded((prev) => !prev)}
                className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-cyan-300"
              >
                {expanded ? 'Hide' : 'Why?'}
                {expanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
              </button>
            )}
          </div>

          <p className="text-sm leading-snug text-slate-200">{event.narration}</p>

          {/* Pictorial Delta Pills */}
          {(visualChips.some(Boolean) || event.involved_entities.length > 0) && (
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              {visualChips}
              {event.involved_entities.slice(0, 3).map((eid) => (
                <button
                  key={eid}
                  type="button"
                  onClick={() => onInspectEntity?.(eid)}
                  className="rounded-full border border-slate-700/80 bg-slate-950/70 px-2 py-0.5 text-[10px] text-slate-300 hover:border-cyan-400/50 hover:text-cyan-200"
                >
                  @{entityNames[eid] ?? eid}
                </button>
              ))}
            </div>
          )}

          {expanded && factors.length > 0 && (
            <ul className="mt-2 list-disc space-y-0.5 rounded-xl border border-slate-800 bg-slate-950/80 p-3 pl-7 text-xs text-slate-300">
              {factors.map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </motion.article>
  )
}
