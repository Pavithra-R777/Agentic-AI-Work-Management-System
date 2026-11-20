import { FileText, RefreshCw } from 'lucide-react'

export default function ReportsPage({ summary, activities, onRefresh, loading }) {
  const projects = summary?.projects || {}
  const tasks = summary?.tasks || {}
  const employees = summary?.employees || {}
  const statusDist = summary?.task_status_distribution || []
  const priorityDist = summary?.task_priority_distribution || []

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            {summary?.report_name || 'Work Management Reports'}
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Live analytics from PostgreSQL and AI agent activity logs
          </p>
        </div>
        <button
          onClick={onRefresh}
          disabled={loading}
          className="flex items-center gap-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm px-4 py-2.5 rounded-lg"
        >
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard label="Projects" value={projects.total ?? 0} sub={`${projects.completed ?? 0} completed · ${projects.in_progress ?? 0} active`} />
        <MetricCard label="Tasks" value={tasks.total ?? 0} sub={`${tasks.completion_percentage ?? 0}% complete`} />
        <MetricCard label="Employees" value={employees.total ?? 0} sub="Active workforce" />
        <MetricCard label="Agent Runs" value={summary?.agent_activities?.total ?? activities.length} sub="Logged executions" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
          <h3 className="font-semibold mb-3">Task Status Distribution</h3>
          {statusDist.length === 0 ? (
            <p className="text-sm text-slate-500">No task status data yet.</p>
          ) : (
            <div className="space-y-2.5">
              {statusDist.map((item, idx) => (
                <div key={idx} className="flex justify-between text-sm bg-slate-900/60 px-3 py-2 rounded-lg">
                  <span className="text-slate-300">{item.status || item.label || 'Unknown'}</span>
                  <span className="font-semibold text-cyan-400">{item.count ?? item.value ?? 0}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
          <h3 className="font-semibold mb-3">Task Priority Distribution</h3>
          {priorityDist.length === 0 ? (
            <p className="text-sm text-slate-500">No task priority data yet.</p>
          ) : (
            <div className="space-y-2.5">
              {priorityDist.map((item, idx) => (
                <div key={idx} className="flex justify-between text-sm bg-slate-900/60 px-3 py-2 rounded-lg">
                  <span className="text-slate-300">{item.priority || item.label || 'Unknown'}</span>
                  <span className="font-semibold text-violet-400">{item.count ?? item.value ?? 0}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
        <div className="flex items-center gap-2 mb-4">
          <FileText size={17} className="text-cyan-400" />
          <h3 className="font-semibold">Recent Agent Activities ({activities.length})</h3>
        </div>
        {activities.length === 0 ? (
          <p className="text-sm text-slate-500">No agent activities logged yet.</p>
        ) : (
          <div className="space-y-2">
            {activities.slice(0, 12).map((act, idx) => (
              <div
                key={act.id || idx}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 rounded-lg bg-slate-900/60 border border-slate-800 text-xs"
              >
                <div>
                  <span className="font-semibold text-cyan-400">{act.agent_name || 'Agent'}</span>
                  <span className="text-slate-400 ml-2">{act.action || act.details || act.summary || ''}</span>
                </div>
                <span className="text-slate-500">{act.created_at || act.timestamp || ''}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function MetricCard({ label, value, sub }) {
  return (
    <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="text-3xl font-bold mt-2">{value}</p>
      <p className="text-xs text-slate-500 mt-1.5">{sub}</p>
    </div>
  )
}
