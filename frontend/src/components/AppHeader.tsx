import { Compass, Cpu, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useWorldSimStore } from '../stores/useWorldSimStore'

export function AppHeader() {
  const health = useWorldSimStore((s) => s.health)

  return (
    <header className="sticky top-0 z-30 border-b border-indigo-400/20 bg-slate-950/75 backdrop-blur-xl">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5 text-white transition hover:opacity-90">
          <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 via-indigo-500 to-fuchsia-500 text-white shadow-md shadow-indigo-500/30">
            <Compass className="h-4 w-4" />
          </span>
          <div className="flex items-baseline gap-2">
            <span className="bg-gradient-to-r from-cyan-300 via-white to-fuchsia-300 bg-clip-text text-base font-bold tracking-tight text-transparent">
              WorldSim
            </span>
            <span className="hidden text-xs text-slate-400 sm:inline">
              What-If Simulation Sandbox
            </span>
          </div>
        </Link>

        <div className="flex items-center gap-3 text-xs">
          {health ? (
            <div
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1 font-medium ${
                health.llm_provider === 'gemini'
                  ? 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200'
                  : 'border-amber-400/40 bg-amber-500/15 text-amber-200'
              }`}
              title={
                health.llm_provider === 'gemini'
                  ? 'Connected to Google Gemini API'
                  : 'Running offline Mock provider — add GEMINI_API_KEY in backend/.env for full AI'
              }
            >
              {health.llm_provider === 'gemini' ? (
                <Sparkles className="h-3.5 w-3.5" />
              ) : (
                <Cpu className="h-3.5 w-3.5" />
              )}
              <span>
                {health.llm_provider === 'gemini' ? 'Gemini AI Live' : 'Mock Mode (Add Gemini Key)'}
              </span>
            </div>
          ) : (
            <span className="rounded-full border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-400">
              Connecting…
            </span>
          )}
        </div>
      </div>
    </header>
  )
}
