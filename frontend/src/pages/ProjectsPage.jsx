import { useState } from 'react'
import { CalendarDays, FolderKanban, Plus, Trash2, AlertCircle } from 'lucide-react'
import { apiRequest } from '../api/client'

export default function ProjectsPage({ projects, employees, onRefresh }) {
  const [showForm, setShowForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    name: '',
    description: '',
    status: 'Planning',
    priority: 'Medium',
    start_date: '',
    deadline: '',
    manager_id: '',
  })

  const employeeMap = Object.fromEntries(
    employees.map(e => [e.id, e.name || `Employee #${e.id}`])
  )

  async function handleCreate(e) {
    e.preventDefault()
    if (!form.name.trim()) return
    setSubmitting(true)
    setError('')
    try {
      await apiRequest('/projects/', {
        method: 'POST',
        body: JSON.stringify({
          name: form.name.trim(),
          description: form.description.trim() || null,
          status: form.status,
          priority: form.priority,
          start_date: form.start_date || null,
          deadline: form.deadline || null,
          manager_id: form.manager_id ? Number(form.manager_id) : null,
        }),
      })
      setForm({
        name: '',
        description: '',
        status: 'Planning',
        priority: 'Medium',
        start_date: '',
        deadline: '',
        manager_id: '',
      })
      setShowForm(false)
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to create project')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await apiRequest(`/projects/${id}`, { method: 'DELETE' })
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to delete project')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Projects</h1>
          <p className="text-sm text-slate-400 mt-1">
            Create and manage projects in PostgreSQL
          </p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg transition"
        >
          <Plus size={17} /> {showForm ? 'Cancel' : 'New Project'}
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-4"
        >
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Project Name *</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={e => setForm({ ...form, name: e.target.value })}
              placeholder="e.g., AI Research Portal"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Manager (optional)</label>
            <select
              value={form.manager_id}
              onChange={e => setForm({ ...form, manager_id: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            >
              <option value="">Unassigned</option>
              {employees.map(emp => (
                <option key={emp.id} value={emp.id}>
                  {emp.name} ({emp.department || 'Team'})
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="block text-xs text-slate-400 mb-1.5">Description</label>
            <input
              type="text"
              value={form.description}
              onChange={e => setForm({ ...form, description: e.target.value })}
              placeholder="Brief project goal or scope"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Status</label>
            <select
              value={form.status}
              onChange={e => setForm({ ...form, status: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            >
              <option value="Planning">Planning</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
              <option value="On Hold">On Hold</option>
            </select>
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
              {submitting ? 'Saving...' : 'Create Project'}
            </button>
          </div>
        </form>
      )}

      {projects.length === 0 ? (
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-10 text-center">
          <FolderKanban className="mx-auto text-slate-600 mb-3" size={28} />
          <p className="text-sm text-slate-400">
            No projects yet. Click <span className="text-cyan-400">+ New Project</span> to create one.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {projects.map(project => (
            <div
              key={project.id}
              className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 flex flex-col justify-between gap-4"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-semibold text-white">{project.name}</h3>
                  <button
                    onClick={() => handleDelete(project.id)}
                    className="text-slate-500 hover:text-red-400 transition"
                    title="Delete project"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
                <p className="text-xs text-slate-400 mt-2">
                  {project.description || 'No description provided.'}
                </p>
                <div className="mt-4">
                  <div className="flex justify-between text-xs mb-1.5">
                    <span className="text-slate-500">Task completion</span>
                    <span className="text-slate-300">{project.completed_task_count || 0} / {project.task_count || 0} tasks ({Number(project.progress_percent || 0).toFixed(0)}%)</span>
                  </div>
                  <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-cyan-400 rounded-full" style={{ width: `${Number(project.progress_percent || 0)}%` }} />
                  </div>
                </div>
              </div>

              <div className="space-y-2 pt-3 border-t border-slate-800 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Status</span>
                  <span className="px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400">
                    {project.status || 'Planning'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Priority</span>
                  <span className="text-slate-300">{project.priority || 'Medium'}</span>
                </div>
                {project.manager_id && (
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500">Manager</span>
                    <span className="text-slate-300">
                      {employeeMap[project.manager_id] || `#${project.manager_id}`}
                    </span>
                  </div>
                )}
                {(project.start_date || project.deadline) && (
                  <div className="flex items-center gap-1.5 text-slate-400 pt-1">
                    <CalendarDays size={13} />
                    <span>
                      {project.start_date || '—'} → {project.deadline || '—'}
                    </span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
