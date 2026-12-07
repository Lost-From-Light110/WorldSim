import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppHeader } from './components/AppHeader'
import { AftermathPage } from './pages/AftermathPage'
import { DashboardPage } from './pages/DashboardPage'
import { SimulationPage } from './pages/SimulationPage'
import { WorldPreviewPage } from './pages/WorldPreviewPage'
import { useWorldSimStore } from './stores/useWorldSimStore'

export function App() {
  const fetchHealth = useWorldSimStore((s) => s.fetchHealth)

  useEffect(() => {
    void fetchHealth()
  }, [fetchHealth])

  return (
    <BrowserRouter>
      <div className="min-h-screen text-slate-100">
        <AppHeader />
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/preview" element={<WorldPreviewPage />} />
          <Route path="/simulations/:id" element={<SimulationPage />} />
          <Route path="/simulations/:id/aftermath" element={<AftermathPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}

export default App
