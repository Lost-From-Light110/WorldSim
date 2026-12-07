import { Brain, HeartHandshake, Sparkles, Target, Users } from 'lucide-react'
import type { EntityModel } from '../../types/worldsim'

const STANCE_COLOR: Record<string, string> = {
  allied: 'text-emerald-300',
  friendly: 'text-cyan-300',
  neutral: 'text-slate-400',
  suspicious: 'text-amber-300',
  rival: 'text-orange-300',
  hostile: 'text-rose-300',
}

interface AgentProfilePanelProps {
  entities: EntityModel[]
  selectedEntityId: string | null
  onSelectEntity: (id: string) => void
  entityNames: Record<string, string>
}

export function AgentProfilePanel({
  entities,
  selectedEntityId,
  onSelectEntity,
  entityNames,
}: AgentProfilePanelProps) {
  const inspected = entities.find((e) => e.id === selectedEntityId) ?? entities[0] ?? null

  return (
    <div className="rounded-2xl border border-indigo-400/20 bg-slate-900/75 p-4 shadow-lg backdrop-blur-md space-y-3.5">
      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-300">
        <Users className="h-4 w-4" />
        Cast &amp; Status ({entities.length})
      </div>

      <div className="flex flex-wrap gap-1.5">
        {entities.map((ent) => (
          <button
            key={ent.id}
            type="button"
            onClick={() => onSelectEntity(ent.id)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition ${
              inspected?.id === ent.id
                ? 'border-cyan-400 bg-cyan-400/20 text-white'
                : 'border-slate-700 bg-slate-950/70 text-slate-300 hover:border-indigo-400/60'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                ent.status === 'active'
                  ? 'bg-emerald-400'
                  : ent.status === 'eliminated'
                    ? 'bg-rose-400'
                    : 'bg-amber-400'
              }`}
            />
            {ent.name}
          </button>
        ))}
      </div>

      {inspected && (
        <div className="space-y-3 border-t border-slate-800 pt-3 text-xs">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-white">{inspected.name}</h3>
              <p className="mt-0.5 text-slate-400">{inspected.description}</p>
            </div>
            <span className="shrink-0 rounded-full bg-indigo-500/20 px-2.5 py-0.5 font-mono-code text-[11px] font-bold text-cyan-200">
              {Math.round(inspected.momentum ?? 50)}%
            </span>
          </div>

          {inspected.status_effects.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {inspected.status_effects.map((ef) => (
                <span
                  key={ef}
                  className="rounded-full bg-amber-400/20 px-2 py-0.5 text-[10px] font-semibold text-amber-200"
                >
                  ⚡ {ef}
                </span>
              ))}
            </div>
          )}

          {/* Compact Resource Meters (no ugly RPG stat tables!) */}
          {Object.keys(inspected.resources).length > 0 && (
            <div className="space-y-1.5">
              {Object.entries(inspected.resources).slice(0, 3).map(([k, r]) => {
                const pct =
                  r.max_value && r.max_value > 0
                    ? Math.max(0, Math.min(100, (r.amount / r.max_value) * 100))
                    : 60
                return (
                  <div key={k} className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="capitalize text-slate-300">{k.replace('_', ' ')}</span>
                      <span className="font-mono-code text-emerald-300">
                        {r.amount}
                        {r.unit ? ` ${r.unit}` : ''}
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-cyan-400 transition-all duration-300"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          {/* Abilities */}
          {inspected.abilities.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-fuchsia-400" />
              {inspected.abilities.map((ab) => (
                <span
                  key={ab.name}
                  title={ab.description}
                  className="rounded-full border border-fuchsia-400/30 bg-fuchsia-500/15 px-2 py-0.5 text-[11px] text-fuchsia-200"
                >
                  {ab.name}
                </span>
              ))}
            </div>
          )}

          {/* Relationships */}
          {Object.keys(inspected.relationships).length > 0 && (
            <div className="space-y-1">
              <p className="flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                <HeartHandshake className="h-3 w-3 text-sky-400" />
                Vibes
              </p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(inspected.relationships).map(([otherId, rel]) => (
                  <span
                    key={otherId}
                    className="rounded-lg border border-slate-800 bg-slate-950/80 px-2 py-1 text-[11px]"
                  >
                    <span className="text-slate-200">{entityNames[otherId] ?? otherId}: </span>
                    <span className={`font-semibold capitalize ${STANCE_COLOR[rel.stance] ?? 'text-slate-300'}`}>
                      {rel.stance}
                    </span>
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Primary Goal */}
          {inspected.goals[0] && (
            <div className="flex items-start gap-1.5 rounded-xl bg-slate-950/60 p-2.5 text-[11px] text-slate-300">
              <Target className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
              <span>{inspected.goals[0]}</span>
            </div>
          )}

          {/* Last Memory */}
          {inspected.memory.length > 0 && (
            <div className="flex items-start gap-1.5 text-[11px] text-slate-400">
              <Brain className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-400" />
              <span>
                Last thought (T{inspected.memory[inspected.memory.length - 1].turn}):{' '}
                {inspected.memory[inspected.memory.length - 1].summary}
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
