import type {
  AftermathReport,
  HealthStatus,
  InterventionPreview,
  SimulationDetail,
  SimulationEvent,
  SimulationSettings,
  SimulationSummary,
  WorldPreviewResponse,
  WorldSnapshot,
  WorldSpecification,
} from '../types/worldsim'

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  })

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json()
      if (typeof body?.detail === 'string') {
        message = body.detail
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(message)
  }

  return response.json() as Promise<T>
}

export const api = {
  getHealth: () => request<HealthStatus>('/api/health'),

  previewWorld: (prompt: string) =>
    request<WorldPreviewResponse>('/api/worlds/preview', {
      method: 'POST',
      body: JSON.stringify({ prompt }),
    }),

  listSimulations: () => request<SimulationSummary[]>('/api/simulations'),

  createSimulation: (payload: {
    prompt: string
    specification: WorldSpecification
    settings?: SimulationSettings
    seed?: number
  }) =>
    request<SimulationDetail>('/api/simulations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getSimulation: (id: string) => request<SimulationDetail>(`/api/simulations/${id}`),

  getSimulationEvents: (id: string) => request<SimulationEvent[]>(`/api/simulations/${id}/events`),

  getSimulationSnapshots: (id: string) =>
    request<WorldSnapshot[]>(`/api/simulations/${id}/snapshots`),

  startSimulation: (id: string) =>
    request<SimulationDetail>(`/api/simulations/${id}/start`, { method: 'POST' }),

  pauseSimulation: (id: string) =>
    request<SimulationDetail>(`/api/simulations/${id}/pause`, { method: 'POST' }),

  resumeSimulation: (id: string) =>
    request<SimulationDetail>(`/api/simulations/${id}/resume`, { method: 'POST' }),

  stepSimulation: (id: string) =>
    request<SimulationDetail>(`/api/simulations/${id}/step`, { method: 'POST' }),

  stopSimulation: (id: string) =>
    request<SimulationDetail>(`/api/simulations/${id}/stop`, { method: 'POST' }),

  updateSettings: (id: string, settings: SimulationSettings) =>
    request<SimulationDetail>(`/api/simulations/${id}/settings`, {
      method: 'PATCH',
      body: JSON.stringify(settings),
    }),

  previewIntervention: (id: string, instruction: string) =>
    request<InterventionPreview>(`/api/simulations/${id}/interventions/preview`, {
      method: 'POST',
      body: JSON.stringify({ instruction }),
    }),

  applyIntervention: (id: string, preview: InterventionPreview) =>
    request<SimulationDetail>(`/api/simulations/${id}/interventions/apply`, {
      method: 'POST',
      body: JSON.stringify({
        instruction: preview.instruction,
        summary: preview.summary,
        effects: preview.effects,
        new_rules: preview.new_rules,
      }),
    }),

  getResults: (id: string) => request<AftermathReport>(`/api/simulations/${id}/results`),

  deleteSimulation: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/api/simulations/${id}`, { method: 'DELETE' }),

  clearAllSimulations: () =>
    request<{ deleted_count: number }>('/api/simulations', { method: 'DELETE' }),
}
