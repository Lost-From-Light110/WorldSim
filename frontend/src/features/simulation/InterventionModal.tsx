import { CheckCircle2, Loader2, Sparkles, X, Zap } from 'lucide-react'
import { useState } from 'react'
import { api } from '../../services/api'
import type { InterventionPreview } from '../../types/worldsim'

const QUICK_TWISTS = [
  'Madara absorbs the Ten-Tails and enters the scene',
  'An unexpected billion-dollar investment flips the underdog',
  'A massive storm hits and drains everyone',
]

interface InterventionModalProps {
  simulationId: string
  open: boolean
  onClose: () => void
  onApplied: () => Promise<void>
}

export function InterventionModal({
  simulationId,
  open,
  onClose,
  onApplied,
}: InterventionModalProps) {
  const [instruction, setInstruction] = useState('')
  const [preview, setPreview] = useState<InterventionPreview | null>(null)
  const [loading, setLoading] = useState(false)
  const [applying, setApplying] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!open) return null

  const handlePreview = async (e: React.FormEvent) => {
    e.preventDefault()
    if (instruction.trim().length < 3 || loading) return
    setLoading(true)
    setError(null)
    try {
      const res = await api.previewIntervention(simulationId, instruction.trim())
      setPreview(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not interpret twist')
    } finally {
      setLoading(false)
    }
  }

  const handleApply = async () => {
    if (!preview || applying) return
    setApplying(true)
    setError(null)
    try {
      await api.applyIntervention(simulationId, preview)
      await onApplied()
      setInstruction('')
      setPreview(null)
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to apply twist')
    } finally {
      setApplying(false)
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="twist-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-lg rounded-2xl border border-amber-400/40 bg-slate-900 p-5 shadow-2xl shadow-amber-950/40 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-amber-400 to-pink-500 text-slate-950">
              <Zap className="h-4 w-4" />
            </span>
            <div>
              <h2 id="twist-modal-title" className="text-base font-bold text-white">
                Inject a Plot Twist
              </h2>
              <p className="text-xs text-slate-400">
                Drop a newcomer, buff an underdog, or break the rules mid-simulation.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            aria-label="Close"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handlePreview} className="space-y-3">
          <textarea
            rows={2}
            value={instruction}
            onChange={(e) => {
              setInstruction(e.target.value)
              setPreview(null)
            }}
            placeholder='e.g. "Madara drops in", "Give Elon a surprise buyout", "A virus hits Mars"...'
            className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-amber-400 focus:outline-none"
          />

          <div className="flex flex-wrap gap-1.5">
            {QUICK_TWISTS.map((qt) => (
              <button
                key={qt}
                type="button"
                onClick={() => {
                  setInstruction(qt)
                  setPreview(null)
                }}
                className="rounded-full border border-slate-700 bg-slate-950 px-2.5 py-1 text-[11px] text-slate-300 hover:border-amber-400/60 hover:text-amber-200"
              >
                {qt}
              </button>
            ))}
          </div>

          {error && (
            <p className="rounded-xl border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-xs text-rose-200">
              {error}
            </p>
          )}

          {!preview && (
            <div className="flex justify-end">
              <button
                type="submit"
                disabled={loading || instruction.trim().length < 3}
                className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-400 to-pink-500 px-4 py-2 text-xs font-bold text-slate-950 hover:brightness-110 disabled:opacity-45"
              >
                {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                Preview Changes
              </button>
            </div>
          )}
        </form>

        {preview && (
          <div className="space-y-3 rounded-xl border border-emerald-400/35 bg-emerald-500/10 p-4 text-xs">
            <div className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300" />
              <div className="space-y-1">
                <p className="font-bold text-emerald-200">Validated Twist Preview</p>
                <p className="text-slate-200">{preview.summary}</p>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {preview.effects.map((eff, idx) => (
                <span
                  key={idx}
                  className="rounded-full border border-emerald-400/30 bg-slate-950/80 px-2.5 py-0.5 font-mono-code text-[11px] text-emerald-200"
                >
                  {eff.effect_type}
                  {eff.target_entity_id ? ` → ${eff.target_entity_id}` : ''}
                  {eff.new_entity ? ` → ${eff.new_entity.name}` : ''}
                  {eff.numeric_delta !== null && eff.numeric_delta !== undefined
                    ? ` (${eff.numeric_delta >= 0 ? '+' : ''}${eff.numeric_delta})`
                    : ''}
                </span>
              ))}
            </div>

            {preview.warnings.length > 0 && (
              <p className="text-[11px] text-amber-200">{preview.warnings.join(' · ')}</p>
            )}

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setPreview(null)}
                className="rounded-xl border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                Edit
              </button>
              <button
                type="button"
                disabled={!preview.is_valid || applying}
                onClick={() => void handleApply()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-400 px-4 py-1.5 text-xs font-bold text-slate-950 hover:bg-emerald-300 disabled:opacity-45"
              >
                {applying ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Zap className="h-3.5 w-3.5" />}
                Confirm &amp; Drop Twist
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
