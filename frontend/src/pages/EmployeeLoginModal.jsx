import { useState } from 'react'
import { X, Mail, Lock, User, AlertCircle } from 'lucide-react'
import { apiRequest } from '../api/client'

export default function EmployeeLoginModal({ open, currentUser, onClose, onSwitchUser }) {
  const [mode, setMode] = useState('login')
  const [targetRole, setTargetRole] = useState(
    currentUser?.role === 'employee' ? 'manager' : 'employee'
  )
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (!open) return null

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const endpoint = mode === 'login' ? '/auth/login' : '/auth/register'
      const body =
        mode === 'login'
          ? { email, password, role: targetRole }
          : { name, email, password, role: targetRole }

      const user = await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify(body),
      })
      onSwitchUser({
        name: user.name,
        email: user.email,
        role: user.role,
        title: user.role === 'manager' ? 'Administrator' : 'Employee',
      })
      setPassword('')
      onClose()
    } catch (err) {
      setError(err.message || 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-[#0c1424] border border-slate-800 rounded-2xl p-6 space-y-5 shadow-2xl">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-white">
              {mode === 'login'
                ? `${targetRole === 'manager' ? 'Manager' : 'Employee'} Login`
                : `Register ${targetRole === 'manager' ? 'Manager' : 'Employee'} Account`}
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Currently signed in as:{' '}
              <span className="text-cyan-400">
                {currentUser.name} ({currentUser.title})
              </span>
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <X size={18} />
          </button>
        </div>

        <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-900 border border-slate-800">
          {['employee', 'manager'].map(r => (
            <button
              key={r}
              type="button"
              onClick={() => {
                setTargetRole(r)
                setError('')
              }}
              className={`py-2 rounded-lg text-xs font-semibold capitalize transition ${
                targetRole === r
                  ? 'bg-cyan-500 text-slate-950'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {r}
            </button>
          ))}
        </div>

        {error && (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-xs">
            <AlertCircle size={15} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === 'register' && (
            <div>
              <label className="block text-xs text-slate-400 mb-1">Full Name</label>
              <div className="relative">
                <User size={15} className="absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  required
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder={targetRole === 'manager' ? 'e.g., Manager' : 'e.g., Priya'}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs text-slate-400 mb-1">
              {targetRole === 'manager' ? 'Manager Email' : 'Employee Email'}
            </label>
            <div className="relative">
              <Mail size={15} className="absolute left-3 top-2.5 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder={targetRole === 'manager' ? 'manager@company.com' : 'employee@company.com'}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Password</label>
            <div className="relative">
              <Lock size={15} className="absolute left-3 top-2.5 text-slate-500" />
              <input
                type="password"
                required
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm py-2.5 rounded-lg disabled:opacity-50"
          >
            {loading
              ? 'Please wait...'
              : mode === 'login'
              ? `Sign In as ${targetRole === 'manager' ? 'Manager' : 'Employee'}`
              : `Register ${targetRole === 'manager' ? 'Manager' : 'Employee'} Account`}
          </button>
        </form>

        <div className="text-center text-xs pt-2 border-t border-slate-800">
          <button
            type="button"
            onClick={() => {
              setMode(mode === 'login' ? 'register' : 'login')
              setError('')
            }}
            className="text-cyan-400 hover:underline"
          >
            {mode === 'login'
              ? `New ${targetRole}? Register here`
              : 'Already have an account? Sign in'}
          </button>
        </div>
      </div>
    </div>
  )
}
