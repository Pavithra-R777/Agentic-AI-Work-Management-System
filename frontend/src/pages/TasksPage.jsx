import { useEffect, useMemo, useState } from 'react'
import { CheckSquare, Plus, Trash2, Bot, AlertCircle, ChevronDown, ChevronRight, Clock, UserCheck, Pencil, UserRoundCog } from 'lucide-react'
import { apiRequest } from '../api/client'

export default function TasksPage({ tasks, projects, employees, currentUser, onRefresh }) {
  const [showForm, setShowForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [allocatingId, setAllocatingId] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [details, setDetails] = useState([])
  const [progressDraft, setProgressDraft] = useState({})
  const [expanded, setExpanded] = useState({})
  const [editingTask, setEditingTask] = useState(null)
  const [editForm, setEditForm] = useState({})
  const [reassigningId, setReassigningId] = useState(null)
  const [form, setForm] = useState({
    title: '', description: '', project_id: projects[0]?.id ? String(projects[0].id) : '',
    priority: 'Medium', start_date: '', deadline: '', estimated_hours: '',
  })

  const projectMap = Object.fromEntries(projects.map(p => [p.id, p.name || ('Project #' + p.id)]))
  const employeeMap = Object.fromEntries(employees.map(e => [e.id, e.name]))

  async function loadDetails() {
    try {
      const data = await apiRequest('/work/tasks')
      setDetails(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Could not load transparent task assignments')
    }
  }

  useEffect(() => { loadDetails() }, [tasks])

  const grouped = useMemo(() => {
    const source = details.length ? details : tasks.map(t => ({
      ...t,
      project_name: projectMap[t.project_id],
      assigned_employee: null,
    }))
    return source.reduce((acc, task) => {
      const key = task.project_id
      if (!acc[key]) acc[key] = { id: key, name: task.project_name || projectMap[key] || ('Project #' + key), tasks: [] }
      acc[key].tasks.push(task)
      return acc
    }, {})
  }, [details, tasks, projectMap])

  async function handleCreate(e) {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await apiRequest('/tasks/', {
        method: 'POST',
        body: JSON.stringify({
          title: form.title.trim(),
          description: form.description.trim() || null,
          project_id: Number(form.project_id),
          status: 'Pending',
          priority: form.priority,
          start_date: form.start_date || null,
          deadline: form.deadline || null,
          estimated_hours: form.estimated_hours ? Number(form.estimated_hours) : null,
          actual_hours: 0,
        }),
      })
      setShowForm(false)
      setForm({ title: '', description: '', project_id: projects[0]?.id ? String(projects[0].id) : '', priority: 'Medium', start_date: '', deadline: '', estimated_hours: '' })
      await onRefresh()
      await loadDetails()
    } catch (err) {
      setError(err.message || 'Failed to create task')
    } finally {
      setSubmitting(false)
    }
  }

  function startEdit(task) {
    setEditingTask(task.id)
    setEditForm({
      title: task.title || '',
      description: task.description || '',
      priority: task.priority || 'Medium',
      start_date: task.start_date || '',
      deadline: task.deadline || '',
      estimated_hours: task.estimated_hours ?? '',
    })
    setError('')
  }

  async function saveEdit(taskId) {
    try {
      await apiRequest('/tasks/' + taskId, {
        method: 'PUT',
        body: JSON.stringify({
          title: editForm.title.trim(),
          description: editForm.description.trim() || null,
          priority: editForm.priority,
          start_date: editForm.start_date || null,
          deadline: editForm.deadline || null,
          estimated_hours: editForm.estimated_hours ? Number(editForm.estimated_hours) : null,
        }),
      })
      setEditingTask(null)
      await onRefresh()
      await loadDetails()
    } catch (err) {
      setError(err.message || 'Failed to update task')
    }
  }

  async function handleReassign(taskId, employeeId) {
    if (!employeeId) return
    setReassigningId(taskId)
    try {
      await apiRequest('/task-assignments/reassign/' + taskId + '/' + employeeId, { method: 'POST' })
      await onRefresh()
      await loadDetails()
    } catch (err) {
      setError(err.message || 'Failed to assign/reassign task')
    } finally {
      setReassigningId(null)
    }
  }

  async function handleAutoAllocate(taskId) {
    setAllocatingId(taskId)
    setError('')
    setMessage('')
    try {
      const res = await apiRequest('/agents/task-allocation/allocate/' + taskId, { method: 'POST' })
      setMessage('Task allocated to ' + (res?.assigned_employee?.name || 'the selected employee') + '. The decision and candidate scores are stored in the audit log.')
      await onRefresh()
      await loadDetails()
    } catch (err) {
      setError(err.message || 'Auto-allocation failed')
    } finally {
      setAllocatingId(null)
    }
  }

  async function updateEmployeeProgress(task) {
    const employee = employees.find(e => e.email?.toLowerCase() === currentUser?.email?.toLowerCase())
    if (!employee) return setError('Your employee profile was not found.')
    const progress = Number(progressDraft[task.id] ?? task.progress_percent ?? 0)
    try {
      await apiRequest('/tasks/' + task.id + '/progress', {
        method: 'POST',
        body: JSON.stringify({
          progress_percent: progress,
          actual_hours: task.actual_hours || 0,
          employee_email: employee.email,
        }),
      })
      await onRefresh()
      await loadDetails()
    } catch (err) {
      setError(err.message || 'Could not update task progress')
    }
  }

  async function handleDelete(id) {
    try {
      await apiRequest('/tasks/' + id, { method: 'DELETE' })
      await onRefresh()
      await loadDetails()
    } catch (err) {
      setError(err.message || 'Failed to delete task')
    }
  }

  function canEmployeeEdit(task) {
    return currentUser?.role === 'employee' &&
      task.assigned_employee?.id === employees.find(e => e.email?.toLowerCase() === currentUser?.email?.toLowerCase())?.id
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Tasks</h1>
          <p className="text-sm text-slate-400 mt-1">Tasks are grouped by project. Assignments, deadlines, availability, and AI decisions are visible.</p>
        </div>
        {currentUser?.role !== 'employee' && (
          <button onClick={() => setShowForm(!showForm)} disabled={!projects.length} className="flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg disabled:opacity-50">
            <Plus size={17} /> {showForm ? 'Cancel' : 'New Task'}
          </button>
        )}
      </div>

      {error && <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm"><AlertCircle size={17} /> {error}</div>}
      {message && <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-sm">{message}</div>}

      {showForm && (
        <form onSubmit={handleCreate} className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
          <input required value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} placeholder="Task title" className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          <select required value={form.project_id} onChange={e => setForm({ ...form, project_id: e.target.value })} className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
            <option value="">Select project</option>{projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          <input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} placeholder="Description / required skills" className="md:col-span-2 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          <select value={form.priority} onChange={e => setForm({ ...form, priority: e.target.value })} className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"><option>Low</option><option>Medium</option><option>High</option></select>
          <input type="number" min="1" value={form.estimated_hours} onChange={e => setForm({ ...form, estimated_hours: e.target.value })} placeholder="Estimated hours" className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          <input type="date" value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          <input type="datetime-local" value={form.deadline} onChange={e => setForm({ ...form, deadline: e.target.value })} className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          <div className="md:col-span-2 flex justify-end"><button disabled={submitting} className="bg-cyan-500 text-slate-950 font-semibold px-5 py-2.5 rounded-lg disabled:opacity-50">{submitting ? 'Saving...' : 'Create Task'}</button></div>
        </form>
      )}

      <div className="space-y-4">
        {Object.values(grouped).map(group => {
          const open = expanded[group.id] !== false
          return (
            <section key={group.id} className="bg-[#0c1424] border border-slate-800 rounded-xl overflow-hidden">
              <button onClick={() => setExpanded(prev => ({ ...prev, [group.id]: !open }))} className="w-full flex items-center justify-between p-5 text-left hover:bg-slate-900/40">
                <div>
                  <p className="text-xs text-cyan-400">PROJECT</p>
                  <h3 className="font-semibold text-lg">{group.name}</h3>
                  <p className="text-xs text-slate-500 mt-1">{group.tasks.length} task(s)</p>
                </div>
                {open ? <ChevronDown size={19} /> : <ChevronRight size={19} />}
              </button>

              {open && (
                <div className="border-t border-slate-800">
                  {group.tasks.map(task => {
                    const assigned = task.assigned_employee
                    const employeeCanEdit = canEmployeeEdit(task)
                    const reason = task.decision_reason
                    return (
                      <div key={task.id} className="p-5 border-b last:border-0 border-slate-800/70">
                        <div className="flex flex-col xl:flex-row xl:items-start justify-between gap-4">
                          <div className="min-w-0">
                            <div className="flex items-center gap-2">
                              <CheckSquare size={16} className="text-cyan-400" />
                              <h4 className="font-medium text-white">{task.title}</h4>
                            </div>
                            {task.description && <p className="text-xs text-slate-500 mt-1">{task.description}</p>}
                            <div className="flex flex-wrap gap-2 mt-3 text-xs">
                              <span className="px-2 py-1 rounded bg-slate-800 text-slate-300">{task.priority || 'Medium'}</span>
                              <span className="px-2 py-1 rounded bg-slate-800 text-slate-300">{task.status || 'Pending'}</span>
                              <span className="px-2 py-1 rounded bg-slate-800 text-slate-300">Progress: {Number(task.progress_percent || 0).toFixed(0)}%</span>
                              <span className="px-2 py-1 rounded bg-slate-800 text-slate-300 flex items-center gap-1"><Clock size={11} /> Deadline: {task.deadline ? new Date(task.deadline).toLocaleString() : 'Not set'}</span>
                            </div>
                          </div>

                          <div className="min-w-[260px] bg-slate-900/70 rounded-lg p-4">
                            <p className="text-[11px] uppercase tracking-wide text-slate-500">Assigned To</p>
                            <p className="text-sm font-semibold text-white mt-1 flex items-center gap-2">
                              <UserCheck size={14} className="text-cyan-400" />
                              {assigned?.name || 'Not assigned'}
                            </p>
                            {task.allocation_score != null && <p className="text-xs text-slate-500 mt-1">Allocation score: {Number(task.allocation_score).toFixed(3)}</p>}
                          </div>
                        </div>

                        {editingTask === task.id && currentUser?.role !== 'employee' && (
                          <div className="mt-4 p-4 rounded-lg bg-slate-950/70 border border-cyan-500/20 grid grid-cols-1 md:grid-cols-2 gap-3">
                            <input value={editForm.title} onChange={e => setEditForm({...editForm,title:e.target.value})} className="bg-slate-900 border border-slate-700 rounded-md px-3 py-2 text-xs text-white" placeholder="Task title" />
                            <select value={editForm.priority} onChange={e => setEditForm({...editForm,priority:e.target.value})} className="bg-slate-900 border border-slate-700 rounded-md px-3 py-2 text-xs text-white"><option>Low</option><option>Medium</option><option>High</option></select>
                            <textarea value={editForm.description} onChange={e => setEditForm({...editForm,description:e.target.value})} className="md:col-span-2 bg-slate-900 border border-slate-700 rounded-md px-3 py-2 text-xs text-white" placeholder="Description / required skills" />
                            <input type="date" value={editForm.start_date || ''} onChange={e => setEditForm({...editForm,start_date:e.target.value})} className="bg-slate-900 border border-slate-700 rounded-md px-3 py-2 text-xs text-white" />
                            <input type="datetime-local" value={editForm.deadline ? String(editForm.deadline).slice(0,16) : ''} onChange={e => setEditForm({...editForm,deadline:e.target.value})} className="bg-slate-900 border border-slate-700 rounded-md px-3 py-2 text-xs text-white" />
                            <input type="number" min="1" value={editForm.estimated_hours} onChange={e => setEditForm({...editForm,estimated_hours:e.target.value})} className="bg-slate-900 border border-slate-700 rounded-md px-3 py-2 text-xs text-white" placeholder="Estimated hours" />
                            <div className="flex gap-2 justify-end">
                              <button onClick={() => setEditingTask(null)} className="text-xs px-3 py-2 rounded-md bg-slate-800 text-slate-300">Cancel</button>
                              <button onClick={() => saveEdit(task.id)} className="text-xs px-3 py-2 rounded-md bg-cyan-500 text-slate-950 font-semibold">Save Changes</button>
                            </div>
                          </div>
                        )}

                        <div className="flex flex-wrap items-center gap-2 mt-4">
                          {currentUser?.role !== 'employee' && !assigned && (
                            <button onClick={() => handleAutoAllocate(task.id)} disabled={allocatingId === task.id} className="inline-flex items-center gap-1.5 text-xs px-3 py-2 rounded-md bg-violet-500/15 text-violet-300 hover:bg-violet-500/25 disabled:opacity-50">
                              <Bot size={13} /> {allocatingId === task.id ? 'Allocating...' : 'AI Allocate'}
                            </button>
                          )}
                          {employeeCanEdit && task.status !== 'Completed' && (
                            <div className="flex items-center gap-2">
                              <input type="number" min="0" max="100" value={progressDraft[task.id] ?? task.progress_percent ?? 0} onChange={e => setProgressDraft({...progressDraft,[task.id]:e.target.value})} className="w-20 bg-slate-900 border border-slate-700 rounded-md px-2 py-2 text-xs text-white" />
                              <span className="text-xs text-slate-500">%</span>
                              <button onClick={() => updateEmployeeProgress(task)} className="text-xs px-3 py-2 rounded-md bg-cyan-500/10 text-cyan-300">Update Progress</button>
                            </div>
                          )}
                          {currentUser?.role !== 'employee' && (
                            <>
                              <button onClick={() => startEdit(task)} className="inline-flex items-center gap-1.5 text-xs px-3 py-2 rounded-md bg-slate-800 text-slate-300 hover:text-white"><Pencil size={13} /> Edit</button>
                              <select
                                value=""
                                disabled={reassigningId === task.id}
                                onChange={e => handleReassign(task.id, Number(e.target.value))}
                                className="text-xs bg-slate-900 border border-slate-700 rounded-md px-2 py-2 text-slate-300"
                              >
                                <option value="">{assigned ? 'Reassign to...' : 'Assign manually...'}</option>
                                {employees.filter(e => e.id !== assigned?.id && e.employment_status === 'Active').map(e => (
                                  <option key={e.id} value={e.id}>
                                    {e.name}{!e.availability ? ' (Unavailable)' : ''}
                                  </option>
                                ))}
                              </select>
                              <button onClick={() => handleDelete(task.id)} className="inline-flex items-center gap-1.5 text-xs px-3 py-2 rounded-md bg-red-500/10 text-red-300 hover:bg-red-500/20"><Trash2 size={13} /> Cancel Task</button>
                            </>
                          )}
                        </div>

                        <details className="mt-4">
                          <summary className="cursor-pointer text-xs text-cyan-400">Why was this assignment made?</summary>
                          <div className="mt-3 p-4 rounded-lg bg-slate-950/60 border border-slate-800 text-xs text-slate-300">
                            {reason && (
                              <div className="space-y-3">
                                <p><span className="text-slate-500">Decision:</span> {reason.selected_employee_id ? 'Employee selected by AI allocation' : (reason.decision || 'Decision recorded')}</p>
                                {reason.score_breakdown && (
                                  <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                                    {Object.entries(reason.score_breakdown).map(([key, value]) => (
                                      <div key={key} className="bg-slate-900 rounded-md p-2">
                                        <p className="text-[10px] text-slate-500 capitalize">{key.replaceAll('_', ' ')}</p>
                                        <p className="text-sm font-semibold text-white">{typeof value === 'number' && value <= 1 ? Math.round(value * 100) + '%' : value}</p>
                                      </div>
                                    ))}
                                  </div>
                                )}
                                {reason.candidate_scores && reason.candidate_scores.length > 0 && (
                                  <p className="text-slate-400">The system compared {reason.candidate_scores.length} eligible employee(s) and selected the highest-scoring candidate using skill match, capacity, performance and historical reward.</p>
                                )}
                                {reason.selection_strategy && <p className="text-slate-400">Strategy: {reason.selection_strategy}</p>}
                                {reason.reason_context && reason.reason_context.trigger && <p className="text-slate-400">Trigger: {reason.reason_context.trigger.replaceAll('_', ' ')}</p>}
                              </div>
                            )}
                            {!reason && <p>No allocation decision has been recorded yet.</p>}
                          </div>
                        </details>
                      </div>
                    )
                  })}
                </div>
              )}
            </section>
          )
        })}
      </div>
    </div>
  )
}
