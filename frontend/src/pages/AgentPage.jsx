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
        data = await apiRequest('/agents/performance/run', { method: 'POST' })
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

  function renderHumanResult() {
    if (!result) return null
    if (type === 'Progress Monitoring' && result.progress) {
      const p = result.progress
      const risk = result.deadline_risk || {}
      const status = result.overall_status || 'In Progress'
      return (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              ['Completion', `${p.completion_percentage}%`],
              ['Total Tasks', p.total_tasks],
              ['Completed', p.completed_tasks],
              ['Overdue', result.delays?.overdue_tasks || 0],
            ].map(([label,value]) => <div key={label} className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">{label}</p><p className="text-xl font-semibold mt-1">{value}</p></div>)}
          </div>
          <div className="p-4 bg-slate-900 rounded-lg">
            <p className="text-xs text-slate-500">Project status</p>
            <p className="font-semibold mt-1">{status}</p>
            <p className="text-xs text-slate-400 mt-2">{risk.reason || 'Progress is being monitored.'}</p>
          </div>
          {result.bottlenecks?.length > 0 && <div className="p-4 bg-red-500/5 border border-red-500/20 rounded-lg"><p className="text-sm font-semibold text-red-300">Tasks needing attention</p>{result.bottlenecks.map(b => <p key={b.task_id} className="text-xs text-slate-300 mt-2">{b.task_title} — {b.reasons.join(', ')}</p>)}</div>}
        </div>
      )
    }
    if (type === 'Monitoring' && result.task_monitoring) {
      const t = result.task_monitoring
      const p = result.project_monitoring || {}
      const risks = (t.results || []).filter(r => r.monitoring_status === 'Risk Detected')
      return (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Tasks monitored</p><p className="text-xl font-semibold">{t.total_tasks ?? 0}</p></div>
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Tasks at risk</p><p className="text-xl font-semibold">{t.tasks_with_risks ?? 0}</p></div>
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Projects monitored</p><p className="text-xl font-semibold">{p.total_projects ?? 0}</p></div>
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Project risks</p><p className="text-xl font-semibold">{p.projects_with_risks ?? 0}</p></div>
          </div>
          <div className="p-4 bg-slate-900 rounded-lg">
            <p className="text-sm font-semibold">Monitoring status</p>
            <p className="text-xs text-slate-400 mt-1">Isolation Forest: {t.isolation_forest_status || 'Not available'} · Statistical anomalies: {t.statistical_anomalies ?? 0}</p>
          </div>
          {risks.length > 0 && (
            <div className="p-4 bg-red-500/5 border border-red-500/20 rounded-lg">
              <p className="text-sm font-semibold text-red-300">Tasks needing attention</p>
              {risks.slice(0, 10).map(r => (
                <div key={r.task_id} className="mt-3 border-t border-slate-800 pt-3">
                  <p className="text-sm text-white">{r.task_title} · {r.overall_severity}</p>
                  <p className="text-xs text-slate-400 mt-1">{r.detected_risks?.map(x => x.description).join(' ') || 'Risk detected.'}</p>
                </div>
              ))}
            </div>
          )}
          {risks.length === 0 && <p className="text-sm text-emerald-300">No current task risks were detected.</p>}
        </div>
      )
    }
    if (type === 'Performance + SHAP') {
      const employeesEvaluated = result.employees_evaluated ?? result.evaluated_count ?? 0
      const evaluations = result.evaluations || []
      return (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Employees evaluated</p><p className="text-xl font-semibold">{employeesEvaluated}</p></div>
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">High performers</p><p className="text-xl font-semibold">{result.high_performers ?? 0}</p></div>
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Needs attention</p><p className="text-xl font-semibold">{result.needs_attention ?? 0}</p></div>
            <div className="bg-slate-900 rounded-lg p-3"><p className="text-xs text-slate-500">Model</p><p className="text-sm font-semibold mt-1">{result.model_version || 'RF + SHAP'}</p></div>
          </div>
          {evaluations.length > 0 ? evaluations.map(e => (
            <div key={e.employee_id} className="bg-slate-900 rounded-lg p-4">
              <div className="flex justify-between gap-3">
                <div><p className="font-semibold">{e.employee_name}</p><p className="text-sm text-cyan-300">{e.predicted_performance} · Score {Math.round(e.performance_score ?? 0)}/100 · {Math.round(e.assessment_confidence ?? 0)}% assessment confidence</p><p className="text-[11px] text-slate-500 mt-1">RF confidence: {Math.round((e.rf_prediction_confidence || 0) * 100)}%</p></div>
              </div>
              <p className="text-xs text-slate-400 mt-2">Tasks: {e.tasks_completed ?? 0} completed · {e.tasks_pending ?? 0} pending · {e.overdue_tasks ?? 0} overdue · Workload: {e.current_workload ?? 0}/{e.max_workload ?? 0}</p>
              {e.top_supporting_features?.length > 0 && <p className="text-xs text-emerald-300 mt-2">Positive factors: {e.top_supporting_features.map(x => `${x.feature.replaceAll('_',' ')} (${Number(x.shap_value ?? 0).toFixed(3)})`).join(', ')}</p>}
              {e.top_opposing_features?.length > 0 && <p className="text-xs text-amber-300 mt-1">Factors needing attention: {e.top_opposing_features.map(x => `${x.feature.replaceAll('_',' ')} (${Number(x.shap_value ?? 0).toFixed(3)})`).join(', ')}</p>}
            </div>
          )) : (
            <div className="p-4 bg-slate-900 rounded-lg">
              <p className="font-semibold">Performance model</p>
              <p className="text-sm text-slate-400 mt-2">{result.status || result.message || 'Model loaded successfully.'}</p>
              <p className="text-xs text-slate-500 mt-2">Run an employee evaluation to generate Random Forest predictions and SHAP explanations.</p>
            </div>
          )}
        </div>
      )
    }
    return <pre className="whitespace-pre-wrap text-xs text-slate-300 overflow-auto">{JSON.stringify(result, null, 2)}</pre>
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
          {renderHumanResult()}
        </div>
      )}
    </div>
  )
}
