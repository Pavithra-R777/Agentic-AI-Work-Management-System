import { useState } from 'react'
import { Users, Plus, Pencil, UserX, Mail, Briefcase, AlertCircle } from 'lucide-react'
import { apiRequest } from '../api/client'

export default function EmployeesPage({ employees, onRefresh }) {
  const [showForm, setShowForm] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState({
    name: '',
    email: '',
    department: '',
    skills: '',
    availability: true,
    current_workload: 0,
    max_workload: 40,
  })

  async function handleCreate(e) {
    e.preventDefault()
    if (!form.name.trim() || !form.email.trim()) return
    setSubmitting(true)
    setError('')
    try {
      await apiRequest('/employees/', {
        method: 'POST',
        body: JSON.stringify({
          name: form.name.trim(),
          email: form.email.trim(),
          department: form.department.trim() || null,
          skills: form.skills.trim() || null,
          availability: Boolean(form.availability),
          current_workload: Number(form.current_workload) || 0,
          max_workload: Number(form.max_workload) || 40,
        }),
      })
      setForm({
        name: '',
        email: '',
        department: '',
        skills: '',
        availability: true,
        current_workload: 0,
        max_workload: 40,
      })
      setShowForm(false)
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to add employee')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleEdit(emp) {
    const name = window.prompt('Employee name', emp.name || '')
    if (name === null) return
    const department = window.prompt('Department', emp.department || '')
    if (department === null) return
    const skills = window.prompt('Skills (comma-separated)', emp.skills || '')
    if (skills === null) return
    try {
      setEditingId(emp.id)
      await apiRequest('/employees/' + emp.id, {
        method: 'PUT',
        body: JSON.stringify({ name: name.trim(), department: department.trim() || null, skills: skills.trim() || null }),
      })
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to update employee')
    } finally {
      setEditingId(null)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await apiRequest(`/employees/${id}`, { method: 'DELETE' })
      await onRefresh()
    } catch (err) {
      setError(err.message || 'Failed to delete employee')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Employees</h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage team members, skills, and workload capacity
          </p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg transition"
        >
          <Plus size={17} /> {showForm ? 'Cancel' : 'Add Employee'}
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
            <label className="block text-xs text-slate-400 mb-1.5">Full Name *</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={e => setForm({ ...form, name: e.target.value })}
              placeholder="e.g., Priya Nair"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Email *</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={e => setForm({ ...form, email: e.target.value })}
              placeholder="e.g., priya@company.com"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Department</label>
            <input
              type="text"
              value={form.department}
              onChange={e => setForm({ ...form, department: e.target.value })}
              placeholder="e.g., AI Engineering"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Skills (comma-separated)</label>
            <input
              type="text"
              value={form.skills}
              onChange={e => setForm({ ...form, skills: e.target.value })}
              placeholder="e.g., Python, FastAPI, React"
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Current Workload (hrs)</label>
            <input
              type="number"
              min="0"
              value={form.current_workload}
              onChange={e => setForm({ ...form, current_workload: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Max Workload (hrs)</label>
            <input
              type="number"
              min="1"
              value={form.max_workload}
              onChange={e => setForm({ ...form, max_workload: e.target.value })}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div className="md:col-span-2 flex items-center justify-between pt-1">
            <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={form.availability}
                onChange={e => setForm({ ...form, availability: e.target.checked })}
                className="accent-cyan-500"
              />
              Available for task allocation
            </label>

            <button
              type="submit"
              disabled={submitting}
              className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-5 py-2.5 rounded-lg disabled:opacity-50"
            >
              {submitting ? 'Saving...' : 'Add Employee'}
            </button>
          </div>
        </form>
      )}

      {employees.length === 0 ? (
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-10 text-center">
          <Users className="mx-auto text-slate-600 mb-3" size={28} />
          <p className="text-sm text-slate-400">
            No employees yet. Click <span className="text-cyan-400">+ Add Employee</span> to add one.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {employees.map(emp => {
            const current = emp.current_workload ?? 0
            const max = emp.max_workload || 40
            const pct = Math.min(100, Math.round((current / max) * 100))
            const skillList = (emp.skills || '')
              .split(',')
              .map(s => s.trim())
              .filter(Boolean)

            return (
              <div
                key={emp.id}
                className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 flex flex-col justify-between gap-4"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-semibold text-white">{emp.name}</h3>
                      <p className="text-xs text-slate-400 flex items-center gap-1.5 mt-1">
                        <Mail size={12} /> {emp.email}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button onClick={() => handleEdit(emp)} disabled={editingId === emp.id} className="text-slate-500 hover:text-cyan-400 transition" title="Edit employee">
                        <Pencil size={15} />
                      </button>
                      {emp.employment_status !== 'Resigned' && (
                        <button onClick={() => handleDelete(emp.id)} className="text-slate-500 hover:text-red-400 transition" title="Mark as resigned and reallocate active tasks">
                          <UserX size={16} />
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center justify-between mt-3 text-xs">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Briefcase size={12} /> {emp.department || 'General'}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded ${
                        emp.employment_status === 'Resigned'
                          ? 'bg-red-500/10 text-red-400'
                          : emp.availability
                          ? 'bg-emerald-500/10 text-emerald-400'
                          : 'bg-amber-500/10 text-amber-400'
                      }`}
                    >
                      {emp.employment_status === 'Resigned' ? 'Resigned' : emp.availability ? 'Available' : 'Busy'}
                    </span>
                  </div>

                  {skillList.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-3">
                      {skillList.map((skill, idx) => (
                        <span
                          key={idx}
                          className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-300"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="pt-3 border-t border-slate-800">
                  <div className="flex justify-between text-xs mb-1.5">
                    <span className="text-slate-500">Workload</span>
                    <span className="text-slate-300">
                      {current} / {max} hrs ({pct}%)
                    </span>
                  </div>
                  <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        pct > 85 ? 'bg-amber-400' : 'bg-cyan-400'
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
