import { useEffect, useMemo, useState } from 'react'
import { CalendarDays, Plus, Trash2, AlertCircle } from 'lucide-react'
import { apiRequest } from '../api/client'

export default function AvailabilityPage({ employees, currentUser }) {
  const [leaves, setLeaves] = useState([])
  const [showForm, setShowForm] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [form, setForm] = useState({
    employee_id: '',
    start_date: '',
    end_date: '',
    leave_type: 'Leave',
    reason: '',
  })

  const employeeMap = useMemo(
    () => Object.fromEntries(employees.map(e => [e.id, e.name])),
    [employees]
  )

  const currentEmployee = employees.find(
    e => e.email?.toLowerCase() === currentUser?.email?.toLowerCase()
  )

  async function loadLeaves() {
    try {
      const data = await apiRequest('/employee-leaves/')
      setLeaves(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Could not load leave calendar')
    }
  }

  useEffect(() => { loadLeaves() }, [])

  useEffect(() => {
    if (currentUser?.role === 'employee' && currentEmployee) {
      setForm(prev => ({ ...prev, employee_id: String(currentEmployee.id) }))
    }
  }, [currentUser, currentEmployee])

  async function submitLeave(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await apiRequest('/employee-leaves/', {
        method: 'POST',
        body: JSON.stringify({
          employee_id: Number(form.employee_id),
          start_date: form.start_date,
          end_date: form.end_date,
          leave_type: form.leave_type,
          reason: form.reason.trim() || null,
        }),
      })
      setMessage('Leave notice recorded. The autonomous system will use these dates for availability and task allocation.')
      setShowForm(false)
      setForm(prev => ({ ...prev, start_date: '', end_date: '', reason: '' }))
      await loadLeaves()
    } catch (err) {
      setError(err.message || 'Could not record leave')
    }
  }

  async function cancelLeave(id) {
    try {
      await apiRequest('/employee-leaves/' + id, { method: 'DELETE' })
      await loadLeaves()
    } catch (err) {
      setError(err.message || 'Could not cancel leave')
    }
  }

  const visibleLeaves =
    currentUser?.role === 'employee' && currentEmployee
      ? leaves.filter(l => l.employee_id === currentEmployee.id)
      : leaves

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Availability & Leave</h1>
          <p className="text-sm text-slate-400 mt-1">
            Future leave is considered automatically when tasks are assigned, monitored, and reallocated.
          </p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-2.5 rounded-lg">
          <Plus size={17} /> {showForm ? 'Cancel' : 'Add Leave Notice'}
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          <AlertCircle size={17} /> {error}
        </div>
      )}

      {message && <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-sm">{message}</div>}

      {showForm && (
        <form onSubmit={submitLeave} className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
          {currentUser?.role !== 'employee' && (
            <div className="md:col-span-2">
              <label className="block text-xs text-slate-400 mb-1.5">Employee</label>
              <select required value={form.employee_id} onChange={e => setForm({ ...form, employee_id: e.target.value })} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
                <option value="">Select employee</option>
                {employees.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
              </select>
            </div>
          )}

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">From</label>
            <input required type="date" value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">To</label>
            <input required type="date" value={form.end_date} onChange={e => setForm({ ...form, end_date: e.target.value })} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Leave Type</label>
            <select value={form.leave_type} onChange={e => setForm({ ...form, leave_type: e.target.value })} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
              <option>Leave</option><option>Vacation</option><option>Personal</option><option>Medical</option><option>Other</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Note (optional)</label>
            <input value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} placeholder="Optional note" className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
          </div>

          <div className="md:col-span-2 flex justify-end">
            <button type="submit" disabled={!form.employee_id} className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-5 py-2.5 rounded-lg disabled:opacity-50">
              Save Leave Notice
            </button>
          </div>
        </form>
      )}

      <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
        <div className="flex items-center gap-2 mb-4">
          <CalendarDays className="text-cyan-400" size={20} />
          <h3 className="font-semibold">Planned Leave Calendar</h3>
        </div>

        {visibleLeaves.length === 0 ? (
          <p className="text-sm text-slate-500 py-6 text-center">No planned leave recorded.</p>
        ) : (
          <div className="space-y-2">
            {visibleLeaves.map(leave => (
              <div key={leave.id} className="flex flex-col md:flex-row md:items-center justify-between gap-3 p-4 rounded-lg bg-slate-900/70 border border-slate-800">
                <div>
                  <p className="text-sm font-medium text-white">{employeeMap[leave.employee_id] || ('Employee #' + leave.employee_id)}</p>
                  <p className="text-xs text-slate-400 mt-1">{leave.start_date} → {leave.end_date} · {leave.leave_type}</p>
                  {leave.reason && <p className="text-xs text-slate-500 mt-1">{leave.reason}</p>}
                </div>
                <button onClick={() => cancelLeave(leave.id)} className="inline-flex items-center gap-1.5 text-xs text-red-300 hover:text-red-200">
                  <Trash2 size={13} /> Cancel
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
