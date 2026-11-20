import { useState } from 'react'
import { CheckSquare, Plus, Trash2, Bot, AlertCircle } from 'lucide-react'
import { apiRequest } from '../api/client'

export default function TasksPage({ tasks, projects, onRefresh }) {
  const [showForm, setShowForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [allocatingId, setAllocatingId] = useState(null)
  const [allocationMsg, setAllocationMsg] = useState('')
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    title: '',
    description: '',
    project_id: projects[0]?.id ? String(projects[0].id) : '',
    status: 'Pending',
    priority: 'Medium',
    start_date: '',
    deadline: '',
    estimated_hours: '',
    actual_hours: 0,
  })

  const projectMap = Object.fromEntries(
    projects.map(p => [p.id, p.name || `Project #${p.id}`])
  )

  async function handleCreate(e) {
    e.preventDefault()
    if (!form.title.trim() || !form.project_id) return
    setSubmitting(true)
    setError('')
    try {
      await apiRequest('/tasks/', {
        method: 'POST',
        body: JSON.stringify({
          title: form.title.trim(),
          description: form.description.trim() || null,
          project_id: Number(form.project_id),
          status: form.status,
          priority: form.priority,
          start_date: form.start_date || null,
          deadline: form.deadline || null,
          estimated_hours: form.estimated_hours ? Number(form.estimated_hours) : null,
          actual_hours: Number(form.actual_hours) || 0,
        }),
      })
      setForm({
        title: '',
        description: '',
        project_id: projects[0]?.id ? String(projects[0].id) : '',
        status: 'Pending',
        priority: 'Medium',
        start_date: '',
        deadline: '',
        estimated_hours: '',
        actual_hours: 0,
      })
      setShowForm(false)
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to create task')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleStatusChange(task, newStatus) {
    setError('')
    try {
      await apiRequest(`/tasks/${task.id}`, {
        method: 'PUT',
        body: JSON.stringify({
          title: task.title,
          description: task.description ?? null,
          project_id: task.project_id,
          status: newStatus,
          priority: task.priority || 'Medium',
          start_date: task.start_date || null,
          deadline: task.deadline || null,
          estimated_hours: task.estimated_hours ?? null,
          actual_hours: task.actual_hours ?? 0,
        }),
      })
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to update task status')
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await apiRequest(`/tasks/${id}`, { method: 'DELETE' })
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to delete task')
    }
  }

  async function handleAutoAllocate(taskId) {
    setAllocatingId(taskId)
    setError('')
    setAllocationMsg('')
    try {
      const res = await apiRequest(`/agents/task-allocation/allocate/${taskId}`, {
        method: 'POST',
      })
      const empName =
        res?.assigned_employee?.name ||
        res?.employee_name ||
        (res?.employee_id ? `Employee #${res.employee_id}` : 'best match')
      const score = res?.match_score ?? res?.score
      setAllocationMsg(
        `Task #${taskId} allocated to ${empName}${score !== undefined ? ` (score: ${score})` : ''}.`
      )
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Auto-allocation failed')
    } finally {
      setAllocatingId(null)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Tasks</h1>
          <p className="text-sm text-slate-400 mt-1">
            Create tasks, update status, or run AI Task Allocation
          </p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          disabled={projects.length === 0}
          className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg transition disabled:opacity-50"
        >
          <Plus size={17} /> {showForm ? 'Cancel' : 'New Task'}
        </button>
      </div>

      {projects.length === 0 && (
        <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-sm">
          Create at least one project in the <strong>Projects</strong> page before adding tasks.
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      {allocationMsg && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-sm">
          <Bot size={17} />
          <span>{allocationMsg}</span>
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-4"
        >
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Task Title *</label>
            <input
              type="text"
              required
              value={form.title}
              onChange={e => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., Build FastAPI authentication"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Project *</label>
            <select
              required
              value={form.project_id}
              onChange={e => setForm({ ...form, project_id: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            >
              <option value="">Select a project</option>
              {projects.map(p => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="block text-xs text-slate-400 mb-1.5">Description & Required Skills</label>
            <input
              type="text"
              value={form.description}
              onChange={e => setForm({ ...form, description: e.target.value })}
              placeholder="e.g., Implement JWT login using Python and FastAPI"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Priority</label>
            <select
              value={form.priority}
              onChange={e => setForm({ ...form, priority: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            >
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Estimated Hours</label>
            <input
              type="number"
              min="1"
              value={form.estimated_hours}
              onChange={e => setForm({ ...form, estimated_hours: e.target.value })}
              placeholder="e.g., 8"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Start Date</label>
            <input
              type="date"
              value={form.start_date}
              onChange={e => setForm({ ...form, start_date: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Deadline</label>
            <input
              type="date"
              value={form.deadline}
              onChange={e => setForm({ ...form, deadline: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div className="md:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={submitting}
              className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-5 py-2.5 rounded-lg disabled:opacity-50"
            >
              {submitting ? 'Saving...' : 'Create Task'}
            </button>
          </div>
        </form>
      )}

      {tasks.length === 0 ? (
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-10 text-center">
          <CheckSquare className="mx-auto text-slate-600 mb-3" size={28} />
          <p className="text-sm text-slate-400">
            No tasks yet. Click <span className="text-cyan-400">+ New Task</span> to create one.
          </p>
        </div>
      ) : (
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 overflow-x-auto">
          <table className="w-full text-left min-w-[720px]">
            <thead>
              <tr className="text-xs text-slate-500 border-b border-slate-800">
                <th className="py-3 font-medium">Task</th>
                <th className="py-3 font-medium">Project</th>
                <th className="py-3 font-medium">Priority</th>
                <th className="py-3 font-medium">Status</th>
                <th className="py-3 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {tasks.map(task => (
                <tr key={task.id} className="border-b border-slate-800/70 last:border-0">
                  <td className="py-4 pr-3">
                    <p className="text-sm font-medium text-white">{task.title}</p>
                    {task.description && (
                      <p className="text-xs text-slate-500 mt-0.5">{task.description}</p>
                    )}
                  </td>
                  <td className="py-4 text-xs text-slate-400">
                    {projectMap[task.project_id] || `Project #${task.project_id}`}
                  </td>
                  <td className="py-4 text-xs">
                    <span
                      className={
                        task.priority === 'High'
                          ? 'text-red-400'
                          : task.priority === 'Medium'
                          ? 'text-amber-400'
                          : 'text-slate-400'
                      }
                    >
                      {task.priority || 'Medium'}
                    </span>
                  </td>
                  <td className="py-4">
                    <select
                      value={task.status || 'Pending'}
                      onChange={e => handleStatusChange(task, e.target.value)}
                      className="bg-slate-900 border border-slate-700 rounded-md px-2 py-1 text-xs text-cyan-300"
                    >
                      <option value="Pending">Pending</option>
                      <option value="In Progress">In Progress</option>
                      <option value="Completed">Completed</option>
                    </select>
                  </td>
                  <td className="py-4 text-right">
                    <div className="inline-flex items-center gap-2">
                      <button
                        onClick={() => handleAutoAllocate(task.id)}
                        disabled={allocatingId === task.id}
                        className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-md bg-violet-500/15 text-violet-300 hover:bg-violet-500/25 disabled:opacity-50"
                        title="Run Task Allocation Agent"
                      >
                        <Bot size={13} />
                        {allocatingId === task.id ? 'Allocating...' : 'Allocate'}
                      </button>
                      <button
                        onClick={() => handleDelete(task.id)}
                        className="text-slate-500 hover:text-red-400 p-1"
                        title="Delete task"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
