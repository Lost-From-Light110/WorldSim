import { create } from 'zustand'
import { api } from '../services/api'
import type {
  EntityModel,
  HealthStatus,
  SimulationDetail,
  SimulationEvent,
  SimulationSettings,
  SimulationStatus,
  SimulationSummary,
  WorldPreviewResponse,
  WorldRuleModel,
  WorldSnapshot,
  WorldSpecification,
  WorldState,
} from '../types/worldsim'

let activeSocket: WebSocket | null = null

interface WorldSimStore {
  health: HealthStatus | null
  simulations: SimulationSummary[]
  preview: WorldPreviewResponse | null
  activeSimulation: SimulationDetail | null
  activeEvents: SimulationEvent[]
  activeSnapshots: WorldSnapshot[]
  inspectedTurn: number | null
  isProcessingTurn: boolean
  processingTurnNumber: number | null
  wsConnected: boolean
  loading: boolean
  error: string | null

  clearError: () => void
  fetchHealth: () => Promise<void>
  fetchSimulations: () => Promise<void>
  generatePreview: (prompt: string) => Promise<boolean>
  updatePreviewSpec: (updater: (spec: WorldSpecification) => WorldSpecification) => void
  updatePreviewEntity: (entityId: string, updater: (ent: EntityModel) => EntityModel) => void
  addPreviewEntity: (entity: EntityModel) => void
  removePreviewEntity: (entityId: string) => void
  updatePreviewRule: (ruleId: string, updater: (rule: WorldRuleModel) => WorldRuleModel) => void
  addPreviewRule: (rule: WorldRuleModel) => void
  removePreviewRule: (ruleId: string) => void
  commitPreviewAndCreate: () => Promise<string | null>
  loadSimulation: (id: string) => Promise<void>
  connectSocket: (id: string) => void
  disconnectSocket: () => void
  stepTurn: (id: string) => Promise<void>
  startAuto: (id: string) => Promise<void>
  pauseAuto: (id: string) => Promise<void>
  resumeAuto: (id: string) => Promise<void>
  stopSimulation: (id: string) => Promise<void>
  updateSpeed: (id: string, speedSeconds: number) => Promise<void>
  setInspectedTurn: (turn: number | null) => void
  deleteSimulation: (id: string) => Promise<void>
  clearAllSimulations: () => Promise<void>
}

export const useWorldSimStore = create<WorldSimStore>((set, get) => ({
  health: null,
  simulations: [],
  preview: null,
  activeSimulation: null,
  activeEvents: [],
  activeSnapshots: [],
  inspectedTurn: null,
  isProcessingTurn: false,
  processingTurnNumber: null,
  wsConnected: false,
  loading: false,
  error: null,

  clearError: () => set({ error: null }),

  fetchHealth: async () => {
    try {
      const health = await api.getHealth()
      set({ health })
    } catch {
      // Backend might still be starting
    }
  },

  fetchSimulations: async () => {
    try {
      const simulations = await api.listSimulations()
      set({ simulations })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to load simulations' })
    }
  },

  generatePreview: async (prompt: string) => {
    set({ loading: true, error: null })
    try {
      const preview = await api.previewWorld(prompt)
      set({ preview, loading: false })
      return true
    } catch (err) {
      set({
        loading: false,
        error: err instanceof Error ? err.message : 'Failed to generate world preview',
      })
      return false
    }
  },

  updatePreviewSpec: (updater) => {
    const current = get().preview
    if (!current) return
    set({
      preview: {
        ...current,
        specification: updater(current.specification),
      },
    })
  },

  updatePreviewEntity: (entityId, updater) => {
    get().updatePreviewSpec((spec) => ({
      ...spec,
      entities: spec.entities.map((e) => (e.id === entityId ? updater(e) : e)),
    }))
  },

  addPreviewEntity: (entity) => {
    get().updatePreviewSpec((spec) => ({
      ...spec,
      entities: [...spec.entities, entity],
    }))
  },

  removePreviewEntity: (entityId) => {
    get().updatePreviewSpec((spec) => ({
      ...spec,
      entities: spec.entities.filter((e) => e.id !== entityId),
    }))
  },

  updatePreviewRule: (ruleId, updater) => {
    get().updatePreviewSpec((spec) => ({
      ...spec,
      world_rules: spec.world_rules.map((r) => (r.id === ruleId ? updater(r) : r)),
    }))
  },

  addPreviewRule: (rule) => {
    get().updatePreviewSpec((spec) => ({
      ...spec,
      world_rules: [...spec.world_rules, rule],
    }))
  },

  removePreviewRule: (ruleId) => {
    get().updatePreviewSpec((spec) => ({
      ...spec,
      world_rules: spec.world_rules.filter((r) => r.id !== ruleId),
    }))
  },

  commitPreviewAndCreate: async () => {
    const current = get().preview
    if (!current) return null
    set({ loading: true, error: null })
    try {
      const sim = await api.createSimulation({
        prompt: current.prompt,
        specification: current.specification,
      })
      const [events, snapshots] = await Promise.all([
        api.getSimulationEvents(sim.id),
        api.getSimulationSnapshots(sim.id),
      ])
      set({
        activeSimulation: sim,
        activeEvents: events,
        activeSnapshots: snapshots,
        inspectedTurn: null,
        loading: false,
      })
      void get().fetchSimulations()
      return sim.id
    } catch (err) {
      set({
        loading: false,
        error: err instanceof Error ? err.message : 'Failed to create simulation',
      })
      return null
    }
  },

  loadSimulation: async (id: string) => {
    set({ loading: true, error: null, inspectedTurn: null })
    try {
      const [sim, events, snapshots] = await Promise.all([
        api.getSimulation(id),
        api.getSimulationEvents(id),
        api.getSimulationSnapshots(id),
      ])
      set({
        activeSimulation: sim,
        activeEvents: events,
        activeSnapshots: snapshots,
        loading: false,
      })
    } catch (err) {
      set({
        loading: false,
        error: err instanceof Error ? err.message : 'Failed to load simulation',
      })
    }
  },

  connectSocket: (id: string) => {
    get().disconnectSocket()
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const url = `${proto}://${window.location.host}/ws/simulations/${id}`
    const ws = new WebSocket(url)
    activeSocket = ws

    ws.onopen = () => set({ wsConnected: true })
    ws.onclose = () => {
      if (activeSocket === ws) {
        set({ wsConnected: false })
      }
    }
    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data) as {
          type: string
          next_turn?: number
          turn_number?: number
          status?: SimulationStatus
          world_state?: WorldState
          events?: SimulationEvent[]
          message?: string
        }

        if (msg.type === 'turn_started') {
          set({ isProcessingTurn: true, processingTurnNumber: msg.next_turn ?? null })
        } else if (msg.type === 'turn_completed') {
          const currentSim = get().activeSimulation
          const incomingEvents = msg.events ?? []
          const existingIds = new Set(get().activeEvents.map((e) => e.id))
          const mergedEvents = [
            ...get().activeEvents,
            ...incomingEvents.filter((e) => !existingIds.has(e.id)),
          ]

          set({
            isProcessingTurn: false,
            processingTurnNumber: null,
            activeEvents: mergedEvents,
            activeSimulation:
              currentSim && msg.world_state
                ? {
                    ...currentSim,
                    current_turn: msg.turn_number ?? currentSim.current_turn,
                    status: msg.status ?? currentSim.status,
                    world_state: msg.world_state,
                  }
                : currentSim,
          })

          // Keep historical snapshots in sync for timeline navigation
          void api.getSimulationSnapshots(id).then((snaps) => {
            set({ activeSnapshots: snaps })
          })
        } else if (msg.type === 'status_changed') {
          const currentSim = get().activeSimulation
          if (currentSim && msg.status) {
            set({
              activeSimulation: {
                ...currentSim,
                status: msg.status,
              },
              isProcessingTurn: msg.status === 'running' ? get().isProcessingTurn : false,
            })
          }
        } else if (msg.type === 'error' && msg.message) {
          set({ error: msg.message, isProcessingTurn: false, processingTurnNumber: null })
        }
      } catch {
        // Ignore malformed socket frames
      }
    }
  },

  disconnectSocket: () => {
    if (activeSocket) {
      activeSocket.close()
      activeSocket = null
    }
    set({ wsConnected: false })
  },

  stepTurn: async (id: string) => {
    if (get().isProcessingTurn) return
    const next = (get().activeSimulation?.current_turn ?? 0) + 1
    set({ isProcessingTurn: true, processingTurnNumber: next, error: null, inspectedTurn: null })
    try {
      const sim = await api.stepSimulation(id)
      const [events, snapshots] = await Promise.all([
        api.getSimulationEvents(id),
        api.getSimulationSnapshots(id),
      ])
      set({
        activeSimulation: sim,
        activeEvents: events,
        activeSnapshots: snapshots,
        isProcessingTurn: false,
        processingTurnNumber: null,
      })
    } catch (err) {
      set({
        isProcessingTurn: false,
        processingTurnNumber: null,
        error: err instanceof Error ? err.message : 'Failed to advance turn',
      })
    }
  },

  startAuto: async (id: string) => {
    set({ error: null, inspectedTurn: null })
    try {
      const sim = await api.startSimulation(id)
      set({ activeSimulation: sim })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to start simulation' })
    }
  },

  pauseAuto: async (id: string) => {
    set({ error: null })
    try {
      const sim = await api.pauseSimulation(id)
      set({ activeSimulation: sim, isProcessingTurn: false, processingTurnNumber: null })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to pause simulation' })
    }
  },

  resumeAuto: async (id: string) => {
    set({ error: null, inspectedTurn: null })
    try {
      const sim = await api.resumeSimulation(id)
      set({ activeSimulation: sim })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to resume simulation' })
    }
  },

  stopSimulation: async (id: string) => {
    set({ error: null })
    try {
      const sim = await api.stopSimulation(id)
      set({ activeSimulation: sim, isProcessingTurn: false, processingTurnNumber: null })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to stop simulation' })
    }
  },

  updateSpeed: async (id: string, speedSeconds: number) => {
    const current = get().activeSimulation
    if (!current) return
    const nextSettings: SimulationSettings = {
      ...current.settings,
      speed_seconds: speedSeconds,
    }
    try {
      const sim = await api.updateSettings(id, nextSettings)
      set({ activeSimulation: sim })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to update speed' })
    }
  },

  setInspectedTurn: (turn) => set({ inspectedTurn: turn }),

  deleteSimulation: async (id: string) => {
    set({ error: null })
    try {
      await api.deleteSimulation(id)
      set((state) => ({
        simulations: state.simulations.filter((s) => s.id !== id),
        activeSimulation: state.activeSimulation?.id === id ? null : state.activeSimulation,
      }))
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to delete simulation' })
    }
  },

  clearAllSimulations: async () => {
    set({ error: null })
    try {
      await api.clearAllSimulations()
      set({ simulations: [], activeSimulation: null, activeEvents: [], activeSnapshots: [] })
    } catch (err) {
      set({ error: err instanceof Error ? err.message : 'Failed to clear simulations' })
    }
  },
}))
