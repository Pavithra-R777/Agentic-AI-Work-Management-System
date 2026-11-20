import { useEffect, useState } from 'react'
import { CheckCircle2, Database, RefreshCw, Server, AlertCircle } from 'lucide-react'
import { apiRequest, API_BASE_URL } from '../api/client'

export default function SettingsPage() {
  const [health, setHealth] = useState(null)
  const [dbHealth, setDbHealth] = useState(null)
  const [routes, setRoutes] = useState([])
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function runDiagnostics() {
    setLoading(true)
    setError('')
    try {
      const [h, db, spec] = await Promise.all([
        apiRequest('/health'),
        apiRequest('/db-health'),
        apiRequest('/openapi.json'),
      ])
      setHealth(h)
      setDbHealth(db)
      const list = []
      for (const [path, methods] of Object.entries(spec?.paths || {})) {
        for (const method of Object.keys(methods)) {
          list.push({ method: method.toUpperCase(), path })
        }
      }
      setRoutes(list)
    } catch (err) {
      setError(err.message || 'Diagnostics check failed')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    runDiagnostics()
  }, [])

  const filtered = routes.filter(
    r =>
      r.path.toLowerCase().includes(filter.toLowerCase()) ||
      r.method.toLowerCase().includes(filter.toLowerCase())
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Settings & Diagnostics</h1>
          <p className="text-sm text-slate-400 mt-1">
            Backend API connection, PostgreSQL health, and live OpenAPI routes
          </p>
        </div>
        <button
          onClick={runDiagnostics}
          disabled={loading}
          className="flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg"
        >
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Run Diagnostics
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Server size={15} className="text-cyan-400" />
            <span>API Base URL</span>
          </div>
          <p className="text-sm font-semibold text-white mt-2 break-all">{API_BASE_URL}</p>
        </div>

        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <CheckCircle2 size={15} className="text-emerald-400" />
            <span>FastAPI /health</span>
          </div>
          <p className="text-sm font-semibold text-emerald-400 mt-2">
            {health?.status || (loading ? 'Checking...' : 'Unavailable')}
          </p>
        </div>

        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Database size={15} className="text-violet-400" />
            <span>PostgreSQL /db-health</span>
          </div>
          <p className="text-sm font-semibold text-violet-300 mt-2">
            {dbHealth?.status || dbHealth?.database || (loading ? 'Checking...' : 'Unavailable')}
          </p>
        </div>
      </div>

      <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h3 className="font-semibold">Live OpenAPI Endpoints ({filtered.length})</h3>
          <input
            type="text"
            value={filter}
            onChange={e => setFilter(e.target.value)}
            placeholder="Filter routes (e.g., /agents)..."
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div className="max-h-96 overflow-y-auto space-y-1.5 pr-1">
          {filtered.map((r, idx) => (
            <div
              key={`${r.method}-${r.path}-${idx}`}
              className="flex items-center gap-3 px-3 py-2 rounded-lg bg-slate-900/60 border border-slate-800 text-xs"
            >
              <span className="px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 font-mono w-16 text-center">
                {r.method}
              </span>
              <span className="font-mono text-slate-200">{r.path}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
