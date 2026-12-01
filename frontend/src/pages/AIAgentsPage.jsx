import { useEffect, useState } from 'react'
import {
  Bot,
  Activity,
  TrendingUp,
  Workflow,
  Play,
  AlertCircle,
  CheckCircle2,
  Zap,
} from 'lucide-react'
import { apiRequest } from '../api/client'

const SUB_TABS = [
  { id: 'allocation', label: 'Task Allocation', icon: Bot },
  { id: 'monitoring', label: 'Monitoring & Progress', icon: Activity },
  { id: 'performance', label: 'Performance + SHAP', icon: TrendingUp },
  { id: 'langgraph', label: 'Queries', icon: Workflow },
  { id: 'autonomous', label: 'Autonomous Run', icon: Zap },
]

export default function AIAgentsPage({ tasks, projects, employees, onRefresh }) {
  const [tab, setTab] = useState('allocation')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  // Task Allocation
  const [allocTaskId, setAllocTaskId] = useState(tasks[0]?.id ? String(tasks[0].id) : '')
  const [allocResult, setAllocResult] = useState(null)
  const [fbReward, setFbReward] = useState('0.9')
  const [fbOutcome, setFbOutcome] = useState('Completed on time with high quality')
  const [fbMsg, setFbMsg] = useState('')

  // Monitoring & Progress
  const [monSummary, setMonSummary] = useState(null)
  const [monRunResult, setMonRunResult] = useState(null)
  const [progProjectId, setProgProjectId] = useState(projects[0]?.id ? String(projects[0].id) : '')
  const [progResult, setProgResult] = useState(null)

  // Performance + SHAP
  const [modelStatus, setModelStatus] = useState(null)
  const [perfForm, setPerfForm] = useState({
    employee_id: employees[0]?.id ? String(employees[0].id) : '',
    project_id: projects[0]?.id ? String(projects[0].id) : '',
    attendance_consistency: 92,
    task_completion_timeliness: 88,
    peer_feedback_score: 4.3,
    stakeholder_feedback_sentiment: 4.5,
    task_delays: 8,
    punctuality_rate: 94,
    workload_balance: 82,
  })
  const [perfResult, setPerfResult] = useState(null)

  // LangGraph & Executor
  const [lgQuery, setLgQuery] = useState('')
  const [lgResult, setLgResult] = useState(null)
  const [execDecision, setExecDecision] = useState('')
  const [execPriority, setExecPriority] = useState('Medium')
  const [execActions, setExecActions] = useState('Notify manager\nRebalance workload')
  const [execResult, setExecResult] = useState(null)

  // Autonomous workflow
  const [autoQuery, setAutoQuery] = useState('')
  const [autoResult, setAutoResult] = useState(null)

  useEffect(() => {
    if (tab === 'monitoring') {
      apiRequest('/agents/monitoring/summary').then(setMonSummary).catch(() => {})
    } else if (tab === 'performance') {
      apiRequest('/agents/performance/model-status').then(setModelStatus).catch(() => {})
    }
  }, [tab])

  async function runAllocation() {
    if (!allocTaskId) return
    setBusy(true)
    setError('')
    setFbMsg('')
    try {
      const res = await apiRequest(`/agents/task-allocation/allocate/${allocTaskId}`, {
        method: 'POST',
      })
      setAllocResult(res)
      await onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function sendFeedback(e) {
    e.preventDefault()
    if (!allocResult?.assignment_id) return
    setBusy(true)
    setError('')
    try {
      await apiRequest('/agents/task-allocation/feedback', {
        method: 'POST',
        body: JSON.stringify({
          assignment_id: allocResult.assignment_id,
          reward: Number(fbReward),
          outcome: fbOutcome,
        }),
      })
      setFbMsg('Feedback recorded and stored as historical reward for future allocation scoring.')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runMonitoring() {
    setBusy(true)
    setError('')
    try {
      const res = await apiRequest('/agents/monitoring/run', { method: 'POST' })
      setMonRunResult(res)
      const sum = await apiRequest('/agents/monitoring/summary').catch(() => null)
      if (sum) setMonSummary(sum)
      await onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runProgressMonitoring() {
    if (!progProjectId) return
    setBusy(true)
    setError('')
    try {
      const res = await apiRequest(`/agents/progress-monitoring/run/${progProjectId}`, {
        method: 'POST',
      })
      setProgResult(res)
      await onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runPerformanceEval(e) {
    e.preventDefault()
    if (!perfForm.employee_id) return
    setBusy(true)
    setError('')
    try {
      const res = await apiRequest('/agents/performance/evaluate', {
        method: 'POST',
        body: JSON.stringify({
          employee_id: Number(perfForm.employee_id),
          project_id: perfForm.project_id ? Number(perfForm.project_id) : null,
          attendance_consistency: Number(perfForm.attendance_consistency),
          task_completion_timeliness: Number(perfForm.task_completion_timeliness),
          peer_feedback_score: Number(perfForm.peer_feedback_score),
          stakeholder_feedback_sentiment: Number(perfForm.stakeholder_feedback_sentiment),
          task_delays: Number(perfForm.task_delays),
          punctuality_rate: Number(perfForm.punctuality_rate),
          workload_balance: Number(perfForm.workload_balance),
        }),
      })
      setPerfResult(res)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runLangGraph(e) {
    e.preventDefault()
    if (!lgQuery.trim()) return
    setBusy(true)
    setError('')
    try {
      const res = await apiRequest('/agents/langgraph/run', {
        method: 'POST',
        body: JSON.stringify({
          query: lgQuery.trim(),
          top_k: 5,
          task_id: allocTaskId ? Number(allocTaskId) : null,
          project_id: progProjectId ? Number(progProjectId) : null,
          employee_id: perfForm.employee_id ? Number(perfForm.employee_id) : null,
        }),
      })
      setLgResult(res)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runAutonomousWorkflow(e) {
    e.preventDefault()
    if (!autoQuery.trim()) return
    setBusy(true)
    setError('')
    try {
      const res = await apiRequest('/agents/langgraph/run', {
        method: 'POST',
        body: JSON.stringify({
          query: autoQuery.trim(),
          top_k: 5,
          task_id: allocTaskId ? Number(allocTaskId) : null,
          project_id: progProjectId ? Number(progProjectId) : null,
          employee_id: perfForm.employee_id ? Number(perfForm.employee_id) : null,
          attendance_consistency: Number(perfForm.attendance_consistency),
          task_completion_timeliness: Number(perfForm.task_completion_timeliness),
          peer_feedback_score: Number(perfForm.peer_feedback_score),
          stakeholder_feedback_sentiment: Number(perfForm.stakeholder_feedback_sentiment),
          task_delays: Number(perfForm.task_delays),
          punctuality_rate: Number(perfForm.punctuality_rate),
          workload_balance: Number(perfForm.workload_balance),
        }),
      })
      setAutoResult(res)
      await onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function runActionExecutor(e) {
    e.preventDefault()
    if (!execDecision.trim()) return
    setBusy(true)
    setError('')
    try {
      const res = await apiRequest('/agents/action-executor/execute', {
        method: 'POST',
        body: JSON.stringify({
          decision: execDecision.trim(),
          priority: execPriority,
          recommended_actions: execActions
            .split('\n')
            .map(s => s.trim())
            .filter(Boolean),
        }),
      })
      setExecResult(res)
      await onRefresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Agents Hub</h1>
        <p className="text-sm text-slate-400 mt-1">
          Run Task Allocation, Monitoring, Performance + SHAP, and LangGraph workflows
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {SUB_TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => {
              setTab(id)
              setError('')
            }}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition ${
              tab === id
                ? 'bg-cyan-500 text-slate-950'
                : 'bg-[#0c1424] border border-slate-800 text-slate-300 hover:text-white'
            }`}
          >
            <Icon size={16} />
            {label}
          </button>
        ))}
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      {tab === 'allocation' && (
        <div className="space-y-5">
          <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 flex flex-col sm:flex-row gap-3 sm:items-end">
            <div className="flex-1">
              <label className="block text-xs text-slate-400 mb-1.5">Select Task to Allocate</label>
              <select
                value={allocTaskId}
                onChange={e => setAllocTaskId(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
              >
                <option value="">Choose a task</option>
                {tasks.map(t => (
                  <option key={t.id} value={t.id}>
                    #{t.id} — {t.title} ({t.status})
                  </option>
                ))}
              </select>
            </div>
            <button
              onClick={runAllocation}
              disabled={busy || !allocTaskId}
              className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-5 py-2.5 rounded-lg disabled:opacity-50"
            >
              <Play size={15} /> {busy ? 'Running...' : 'Run Allocation'}
            </button>
          </div>

          {allocResult && (
            <div className="bg-[#0c1424] border border-cyan-500/30 rounded-xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-xs text-cyan-400">{allocResult.selection_strategy}</p>
                  <h3 className="text-lg font-semibold mt-0.5">
                    Assigned to {allocResult.assigned_employee?.name || 'Employee'}
                  </h3>
                  <p className="text-xs text-slate-400">{allocResult.message}</p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-bold text-cyan-400">
                    {Number(allocResult.allocation_score).toFixed(3)}
                  </p>
                  <p className="text-xs text-slate-500">Epsilon: {allocResult.epsilon}</p>
                </div>
              </div>

              {allocResult.score_breakdown && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3 border-t border-slate-800">
                  {Object.entries(allocResult.score_breakdown).map(([k, v]) => (
                    <div key={k} className="bg-slate-900/70 rounded-lg p-3">
                      <p className="text-[11px] text-slate-400 capitalize">{k.replace(/_/g, ' ')}</p>
                      <p className="text-sm font-semibold text-white mt-1">
                        {typeof v === 'number' ? v.toFixed(3) : String(v)}
                      </p>
                    </div>
                  ))}
                </div>
              )}

              <form onSubmit={sendFeedback} className="pt-4 border-t border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Reward (0.0 – 1.0)</label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="1"
                    value={fbReward}
                    onChange={e => setFbReward(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Outcome Note</label>
                  <input
                    type="text"
                    value={fbOutcome}
                    onChange={e => setFbOutcome(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                  />
                </div>
                <button
                  type="submit"
                  disabled={busy}
                  className="bg-violet-500 hover:bg-violet-400 text-white font-semibold text-sm px-4 py-2 rounded-lg"
                >
                  Submit RL Feedback
                </button>
              </form>
              {fbMsg && (
                <p className="text-xs text-emerald-400 flex items-center gap-1.5">
                  <CheckCircle2 size={14} /> {fbMsg}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      {tab === 'monitoring' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-4">
              <h3 className="font-semibold">Task & Anomaly Monitoring</h3>
              <button
                onClick={runMonitoring}
                disabled={busy}
                className="flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2 rounded-lg"
              >
                <Play size={15} /> {busy ? 'Scanning...' : 'Run Monitoring Agent'}
              </button>
              {monRunResult && <KeyValueGrid data={monRunResult} />}
              {monSummary && !monRunResult && <KeyValueGrid data={monSummary} />}
            </div>

            <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-4">
              <h3 className="font-semibold">Project Progress Monitoring</h3>
              <div className="flex gap-2">
                <select
                  value={progProjectId}
                  onChange={e => setProgProjectId(e.target.value)}
                  className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                >
                  <option value="">Select Project</option>
                  {projects.map(p => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
                <button
                  onClick={runProgressMonitoring}
                  disabled={busy || !progProjectId}
                  className="bg-violet-500 hover:bg-violet-400 text-white font-semibold text-sm px-4 py-2 rounded-lg disabled:opacity-50"
                >
                  Analyze
                </button>
              </div>
              {progResult && <KeyValueGrid data={progResult} />}
            </div>
          </div>
        </div>
      )}

      {tab === 'performance' && (
        <div className="space-y-5">
          {modelStatus && (
            <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-4">
              <p className="text-xs text-slate-400 mb-2">Model Status</p>
              <KeyValueGrid data={modelStatus} />
            </div>
          )}

          <form
            onSubmit={runPerformanceEval}
            className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 grid grid-cols-1 sm:grid-cols-3 gap-4"
          >
            <div>
              <label className="block text-xs text-slate-400 mb-1">Employee *</label>
              <select
                required
                value={perfForm.employee_id}
                onChange={e => setPerfForm({ ...perfForm, employee_id: e.target.value })}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
              >
                <option value="">Select Employee</option>
                {employees.map(emp => (
                  <option key={emp.id} value={emp.id}>
                    {emp.name}
                  </option>
                ))}
              </select>
            </div>
            <NumInput label="Attendance (0-100)" value={perfForm.attendance_consistency} onChange={v => setPerfForm({ ...perfForm, attendance_consistency: v })} />
            <NumInput label="Timeliness (0-100)" value={perfForm.task_completion_timeliness} onChange={v => setPerfForm({ ...perfForm, task_completion_timeliness: v })} />
            <NumInput label="Peer Score (1-5)" step="0.1" value={perfForm.peer_feedback_score} onChange={v => setPerfForm({ ...perfForm, peer_feedback_score: v })} />
            <NumInput label="Stakeholder (1-5)" step="0.1" value={perfForm.stakeholder_feedback_sentiment} onChange={v => setPerfForm({ ...perfForm, stakeholder_feedback_sentiment: v })} />
            <NumInput label="Task Delays (0-100)" value={perfForm.task_delays} onChange={v => setPerfForm({ ...perfForm, task_delays: v })} />
            <NumInput label="Punctuality (0-100)" value={perfForm.punctuality_rate} onChange={v => setPerfForm({ ...perfForm, punctuality_rate: v })} />
            <NumInput label="Workload Balance (0-100)" value={perfForm.workload_balance} onChange={v => setPerfForm({ ...perfForm, workload_balance: v })} />
            <div className="flex items-end">
              <button
                type="submit"
                disabled={busy || !perfForm.employee_id}
                className="w-full bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg disabled:opacity-50"
              >
                {busy ? 'Evaluating...' : 'Evaluate + SHAP'}
              </button>
            </div>
          </form>

          {perfResult && (
            <div className="bg-[#0c1424] border border-cyan-500/30 rounded-xl p-5 space-y-4">
              <h3 className="font-semibold text-cyan-400">Performance Prediction & SHAP Impact</h3>
              <KeyValueGrid data={perfResult} />
            </div>
          )}
        </div>
      )}

      {tab === 'autonomous' && (
        <div className="space-y-5">
          <div className="bg-[#0c1424] border border-cyan-500/20 rounded-xl p-5">
            <div className="flex items-start gap-3 mb-4">
              <div className="w-10 h-10 rounded-xl bg-cyan-500/10 flex items-center justify-center">
                <Workflow className="text-cyan-400" size={20} />
              </div>
              <div>
                <h3 className="font-semibold">Autonomous Work Management</h3>
                <p className="text-xs text-slate-400 mt-1">
                  LangGraph routes the request through the relevant agents, combines their results,
                  makes a decision, and executes safe database actions.
                </p>
              </div>
            </div>

            <form onSubmit={runAutonomousWorkflow} className="space-y-3">
              <textarea
                rows={3}
                value={autoQuery}
                onChange={e => setAutoQuery(e.target.value)}
                placeholder="Example: Analyze the current project risks, check progress, and decide what action should be taken."
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
              />
              <button
                type="submit"
                disabled={busy || !autoQuery.trim()}
                className="flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-5 py-2.5 rounded-lg disabled:opacity-50"
              >
                <Play size={15} /> {busy ? 'Running agents...' : 'Run Autonomous Workflow'}
              </button>
            </form>
          </div>

          {autoResult && (
            <>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                <StatusCard label="Mode" value={autoResult.mode || '—'} />
                <StatusCard label="Agents Used" value={autoResult.actions?.join(', ') || '—'} />
                <StatusCard label="Decision" value={autoResult.decision_result?.decision || '—'} />
                <StatusCard label="Priority" value={autoResult.decision_result?.priority || '—'} />
              </div>

              <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
                <h3 className="font-semibold mb-3">Autonomous Response</h3>
                <p className="text-sm text-slate-200 leading-relaxed whitespace-pre-wrap">
                  {autoResult.response || 'No response returned.'}
                </p>
              </div>

              <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
                <h3 className="font-semibold mb-3">Decision Reasoning</h3>
                <KeyValueGrid data={autoResult.decision_result || {}} />
              </div>

              <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
                <h3 className="font-semibold mb-3">Action Executor</h3>
                <KeyValueGrid data={autoResult.action_execution_result || {}} />
              </div>
            </>
          )}
        </div>
      )}

      {tab === 'langgraph' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <form onSubmit={runLangGraph} className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="font-semibold">Queries</h3>
            <textarea
              rows={3}
              value={lgQuery}
              onChange={e => setLgQuery(e.target.value)}
              placeholder="e.g., Summarize project risks and recommend next actions"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
            />
            <button
              type="submit"
              disabled={busy || !lgQuery.trim()}
              className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2 rounded-lg disabled:opacity-50"
            >
              Run Queries
            </button>
            {lgResult && <KeyValueGrid data={lgResult} />}
          </form>

          <form onSubmit={runActionExecutor} className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="font-semibold">Action Executor</h3>
            <input
              type="text"
              value={execDecision}
              onChange={e => setExecDecision(e.target.value)}
              placeholder="Decision (e.g., Reassign delayed tasks)"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
            />
            <select
              value={execPriority}
              onChange={e => setExecPriority(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
            >
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
            </select>
            <textarea
              rows={3}
              value={execActions}
              onChange={e => setExecActions(e.target.value)}
              placeholder="One recommended action per line"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
            />
            <button
              type="submit"
              disabled={busy || !execDecision.trim()}
              className="bg-violet-500 hover:bg-violet-400 text-white font-semibold text-sm px-4 py-2 rounded-lg disabled:opacity-50"
            >
              Execute Action
            </button>
            {execResult && <KeyValueGrid data={execResult} />}
          </form>
        </div>
      )}
    </div>
  )
}

function StatusCard({ label, value }) {
  return (
    <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-4">
      <p className="text-[11px] uppercase tracking-wide text-slate-500">{label}</p>
      <p className="text-sm font-semibold text-cyan-400 mt-2 break-words">{value}</p>
    </div>
  )
}

function NumInput({ label, value, onChange, step = '1' }) {
  return (
    <div>
      <label className="block text-xs text-slate-400 mb-1">{label}</label>
      <input
        type="number"
        step={step}
        value={value}
        onChange={e => onChange(e.target.value)}
        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
      />
    </div>
  )
}

function KeyValueGrid({ data }) {
  if (!data || typeof data !== 'object') return null
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-2">
      {Object.entries(data).map(([key, val]) => (
        <div key={key} className="bg-slate-900/70 border border-slate-800 rounded-lg p-3">
          <p className="text-[11px] text-slate-400 capitalize">{key.replace(/_/g, ' ')}</p>
          <div className="text-xs text-slate-200 mt-1 break-words">
            {Array.isArray(val)
              ? val.map((item, i) => (
                  <div key={i} className="py-0.5">
                    • {typeof item === 'object' ? Object.values(item).join(' · ') : String(item)}
                  </div>
                ))
              : typeof val === 'object' && val !== null
              ? Object.entries(val).map(([sk, sv]) => (
                  <div key={sk} className="flex justify-between gap-2 py-0.5">
                    <span className="text-slate-400">{sk}:</span>
                    <span className="text-cyan-300">{String(sv)}</span>
                  </div>
                ))
              : String(val)}
          </div>
        </div>
      ))}
    </div>
  )
}
