import { useState } from 'react'
import { Bot, Play, RefreshCw, ShieldCheck } from 'lucide-react'
import { apiRequest } from '../api/client'

const META = {
  'Task Allocation': ['Task Allocation Agent', 'Selects the best available employee using skills, capacity, performance, history and calendar availability.'],
  'Progress Monitoring': ['Progress Monitoring Agent', 'Checks project/task progress against deadlines and identifies bottlenecks.'],
  'Monitoring': ['Monitoring Agent', 'Continuously detects task risk, delays and anomalies.'],
  'Performance + SHAP': ['Performance Agent', 'Analyzes employee performance using the existing Random Forest + SHAP workflow.'],
  'Decision': ['Decision Agent', 'Converts agent findings into an explicit autonomous decision with reasoning.'],
  'Action Executor': ['Action Executor', 'Executes approved autonomous actions and records what happened.'],
  'RAG': ['RAG Knowledge Agent', 'Retrieves stored knowledge and decision history for explainable answers.'],
  'Orchestration': ['LangGraph Orchestration', 'Coordinates the specialized agents into the autonomous workflow.'],
}

export default function AgentPage({ type, tasks, projects, employees, onRefresh }) {
  const [taskId, setTaskId] = useState('')
  const [projectId, setProjectId] = useState('')
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const [name, description] = META[type] || [type, 'Autonomous agent']

  async function run() {
    setBusy(true); setError(''); setResult(null)
    try {
      let data
      if (type === 'Task Allocation') {
        data = await apiRequest('/agents/task-allocation/allocate/' + taskId, { method: 'POST' })
      } else if (type === 'Monitoring') {
        data = await apiRequest('/agents/monitoring/run', { method: 'POST' })
      } else if (type === 'Progress Monitoring') {
        data = await apiRequest('/agents/progress-monitoring/run/' + projectId, { method: 'POST' })
      } else if (type === 'Performance + SHAP') {
        data = await apiRequest('/agents/performance/model-status')
      } else if (type === 'Decision') {
        data = await apiRequest('/agents/langgraph/run', {
          method: 'POST',
          body: JSON.stringify({ query: query || 'Analyze current work risks and decide what action should be taken.' }),
        })
      } else if (type === 'Action Executor') {
        data = await apiRequest('/autonomous/run-cycle', { method: 'POST' })
      } else if (type === 'RAG') {
        data = await apiRequest('/agents/rag-llm/query', {
          method: 'POST',
          body: JSON.stringify({ query: query || 'Explain the latest autonomous work decisions.' }),
        })
      } else {
        data = await apiRequest('/autonomous/run', { method: 'POST' })
      }
      setResult(data)
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Agent run failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs uppercase tracking-[2px] text-cyan-400">Autonomous Agent</p>
        <h1 className="text-2xl font-bold mt-1">{name}</h1>
        <p className="text-sm text-slate-400 mt-2 max-w-3xl">{description}</p>
      </div>

      <div className="bg-[#0c1424] border border-cyan-500/20 rounded-xl p-5">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/10 flex items-center justify-center"><Bot className="text-cyan-400" size={20} /></div>
          <div>
            <p className="font-semibold">Autonomous operation</p>
            <p className="text-xs text-slate-500 mt-1">Results are stored in the agent activity history for transparency.</p>
          </div>
        </div>

        {type === 'Task Allocation' && (
          <div className="mt-5 flex gap-2">
            <select value={taskId} onChange={e => setTaskId(e.target.value)} className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
              <option value="">Select task</option>{tasks.map(t => <option key={t.id} value={t.id}>#{t.id} — {t.title}</option>)}
            </select>
            <button disabled={!taskId || busy} onClick={run} className="bg-cyan-500 text-slate-950 px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50"><Play size={15} className="inline mr-1" />Run</button>
          </div>
        )}

        {type === 'Progress Monitoring' && (
          <div className="mt-5 flex gap-2">
            <select value={projectId} onChange={e => setProjectId(e.target.value)} className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
              <option value="">Select project</option>{projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <button disabled={!projectId || busy} onClick={run} className="bg-cyan-500 text-slate-950 px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50">Analyze</button>
          </div>
        )}

        {(type === 'Decision' || type === 'RAG') && (
          <div className="mt-5 space-y-2">
            <textarea value={query} onChange={e => setQuery(e.target.value)} rows={3} placeholder="Ask the agent..." className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
            <button disabled={busy} onClick={run} className="bg-cyan-500 text-slate-950 px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50">Run Agent</button>
          </div>
        )}

        {['Monitoring', 'Performance + SHAP', 'Action Executor', 'Orchestration'].includes(type) && (
          <button disabled={busy} onClick={run} className="mt-5 bg-cyan-500 text-slate-950 px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50">
            {busy ? <RefreshCw size={15} className="inline mr-1 animate-spin" /> : <Play size={15} className="inline mr-1" />}
            {type === 'Action Executor' ? 'Run Autonomous Cycle' : 'Run Analysis'}
          </button>
        )}
      </div>

      {error && <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">{error}</div>}

      {result && (
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-3"><ShieldCheck size={17} className="text-emerald-400" /><h3 className="font-semibold">Transparent Result</h3></div>
          <pre className="text-xs text-slate-300 whitespace-pre-wrap overflow-x-auto">{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}
