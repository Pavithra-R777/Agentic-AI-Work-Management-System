import { useEffect, useState } from 'react'
import {
  LayoutDashboard,
  FolderKanban,
  CheckSquare,
  Users,
  Bot,
  BrainCircuit,
  FileText,
  Settings,
  Search,
  Bell,
  ChevronDown,
  Plus,
  ArrowUpRight,
  CircleCheck,
  AlertTriangle,
  Activity,
  Menu,
  Zap,
  TrendingUp,
  RefreshCw,
  CalendarDays,
  Workflow,
} from 'lucide-react'
import { apiRequest } from './api/client'
import ProjectsPage from './pages/ProjectsPage'
import EmployeesPage from './pages/EmployeesPage'
import TasksPage from './pages/TasksPage'
import KnowledgeCentrePage from './pages/KnowledgeCentrePage'
import AIAgentsPage from './pages/AIAgentsPage'
import AvailabilityPage from './pages/AvailabilityPage'
import AgentPage from './pages/AgentPage'
import ReportsPage from './pages/ReportsPage'
import SettingsPage from './pages/SettingsPage'
import EmployeeLoginModal from './pages/EmployeeLoginModal'

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Projects', icon: FolderKanban },
  { name: 'Tasks', icon: CheckSquare },
  { name: 'Employees', icon: Users },
  { name: 'Availability & Leave', icon: CalendarDays },
  { name: 'Progress Monitoring', icon: Activity },
  { name: 'Monitoring', icon: AlertTriangle },
  { name: 'Performance + SHAP', icon: TrendingUp },
  { name: 'Knowledge Centre', icon: BrainCircuit },
  { name: 'Reports', icon: FileText },
]

const defaultAgents = [
  { name: 'Task Allocation Agent', key: 'task_allocation', detail: 'Evaluating employee-task matching', icon: Users },
  { name: 'Monitoring Agent', key: 'monitoring', detail: 'Monitoring task progress and anomalies', icon: Activity },
  { name: 'Performance Agent', key: 'performance', detail: 'Performance analysis using Random Forest', icon: TrendingUp },
  { name: 'RAG Knowledge Agent', key: 'rag', detail: 'Knowledge retrieval system', icon: BrainCircuit },
]

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [authModalOpen, setAuthModalOpen] = useState(false)
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const saved = localStorage.getItem('current_user')
      return saved ? JSON.parse(saved) : { name: 'Manager', role: 'manager', title: 'Administrator' }
    } catch {
      return { name: 'Manager', role: 'manager', title: 'Administrator' }
    }
  })

  function handleSwitchUser(user) {
    localStorage.setItem('current_user', JSON.stringify(user))
    setCurrentUser(user)
    setActivePage('Overview')
  }
  const [backendStatus, setBackendStatus] = useState('Checking...')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [summary, setSummary] = useState(null)
  const [projects, setProjects] = useState([])
  const [employees, setEmployees] = useState([])
  const [tasks, setTasks] = useState([])
  const [notifications, setNotifications] = useState([])
  const [activities, setActivities] = useState([])

  async function loadOverview() {
    setLoading(true)
    setError('')
    try {
      await apiRequest('/health')
      setBackendStatus('Connected')

      const [summaryRes, projectsRes, tasksRes, empRes, notifRes, actRes] = await Promise.all([
        apiRequest('/reports/summary').catch(() => null),
        apiRequest('/projects/').catch(() => []),
        apiRequest('/tasks/').catch(() => []),
        apiRequest('/employees/').catch(() => []),
        apiRequest('/notifications/').catch(() => []),
        apiRequest('/agent-activities/').catch(() => []),
      ])

      setSummary(summaryRes)
      setProjects(Array.isArray(projectsRes) ? projectsRes : [])
      setTasks(Array.isArray(tasksRes) ? tasksRes : [])
      setEmployees(Array.isArray(empRes) ? empRes : [])
      setNotifications(Array.isArray(notifRes) ? notifRes : [])
      setActivities(Array.isArray(actRes) ? actRes : [])
    } catch (err) {
      setBackendStatus('Offline')
      setError(err.message || 'Backend unavailable')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadOverview()
  }, [])

  const projectMap = Object.fromEntries(projects.map(p => [p.id, p.name || p.title || `Project #${p.id}`]))
  const totalProjects = summary?.projects?.total ?? projects.length
  const openTasks = (summary?.tasks?.pending ?? 0) + (summary?.tasks?.in_progress ?? 0)
  const completedTasks = summary?.tasks?.completed ?? tasks.filter(t => t.status === 'completed').length
  const totalActiveTasks = summary?.tasks?.total ?? (openTasks + completedTasks)
  const completionPct = summary?.tasks?.completion_percentage ?? (totalActiveTasks ? Math.round((completedTasks / totalActiveTasks) * 10000) / 100 : 0)

  return (
    <div className="min-h-screen bg-[#080d19] text-slate-100 flex">
      {/* Sidebar */}
      <aside className={`${sidebarOpen ? 'flex' : 'hidden'} md:flex fixed md:static z-30 w-64 min-h-screen flex-col border-r border-slate-800 bg-[#0c1424]`}>
        <div className="h-20 flex items-center gap-3 px-6 border-b border-slate-800">
          <div className="w-10 h-10 rounded-xl bg-cyan-500 flex items-center justify-center">
            <BrainCircuit className="text-slate-950" size={24} />
          </div>
          <div>
            <h1 className="font-bold text-white text-sm">Agentic AI</h1>
            <p className="text-xs text-slate-500">Work Management</p>
          </div>
        </div>

        <div className="px-4 pt-7">
          <p className="text-[10px] uppercase tracking-[2px] text-slate-500 px-3 mb-3">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation
              .filter(item =>
                currentUser.role === 'employee'
                  ? ['Overview', 'Tasks', 'Availability & Leave', 'Knowledge Centre'].includes(item.name)
                  : true
              )
              .map(item => {
              const Icon = item.icon
              const selected = activePage === item.name
              return (
                <button
                  key={item.name}
                  onClick={() => {
                    setActivePage(item.name)
                    setSidebarOpen(false)
                  }}
                  className={`w-full flex items-center gap-3 px-3 py-3 rounded-lg text-sm transition ${
                    selected
                      ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20'
                      : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                  }`}
                >
                  <Icon size={18} />
                  {item.name}
                </button>
              )
            })}
          </nav>
        </div>

        <div className="mt-auto p-4">
          <button
            onClick={() => setActivePage('Settings')}
            className={`w-full flex items-center gap-3 px-3 py-3 rounded-lg text-sm transition ${
              activePage === 'Settings'
                ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Settings size={18} /> Settings
          </button>

          <button
            onClick={() => setAuthModalOpen(true)}
            className="w-full border-t border-slate-800 pt-4 mt-3 flex items-center gap-3 px-2 text-left hover:bg-slate-800/40 rounded-lg pb-1 transition"
            title="Employee Login / Switch Account"
          >
            <div className="w-9 h-9 rounded-full bg-violet-500/20 text-violet-300 flex items-center justify-center font-semibold uppercase">
              {currentUser.name?.[0] || 'M'}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium truncate">{currentUser.name}</p>
              <p className="text-xs text-slate-500">{currentUser.title}</p>
            </div>
            <ChevronDown size={16} className="ml-auto text-slate-500 shrink-0" />
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 min-w-0">
        {/* Top navigation */}
        <header className="h-20 border-b border-slate-800 bg-[#0c1424]/80 flex items-center justify-between px-5 md:px-8">
          <div className="flex items-center gap-3">
            <button
              className="md:hidden text-slate-300"
              onClick={() => setSidebarOpen(!sidebarOpen)}
            >
              <Menu size={22} />
            </button>
            <div>
              <h2 className="font-semibold text-lg">{activePage}</h2>
              <p className="text-xs text-slate-500 hidden sm:block">
                Autonomous Work Management Platform
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 md:gap-5">
            <div className="hidden sm:flex items-center gap-2 bg-slate-800/60 rounded-lg px-3 py-2 border border-slate-700">
              <Search size={16} className="text-slate-500" />
              <span className="text-xs text-slate-500">Search anything...</span>
            </div>

            <button
              onClick={loadOverview}
              className="text-slate-400 hover:text-white"
              title="Refresh data"
            >
              <RefreshCw size={18} className={loading ? 'animate-spin' : ''} />
            </button>

            <div className="relative">
              <button
                onClick={() => setNotifOpen(!notifOpen)}
                className="relative text-slate-400 hover:text-white"
                title="Notifications"
              >
                <Bell size={19} />
                {notifications.length > 0 && (
                  <span className="absolute -top-1 -right-1 w-2 h-2 bg-cyan-400 rounded-full" />
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-3 w-80 bg-[#0c1424] border border-slate-800 rounded-xl shadow-2xl z-50 overflow-hidden">
                  <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800">
                    <span className="text-xs font-semibold text-white">
                      Notifications ({notifications.length})
                    </span>
                    <button
                      onClick={() => setNotifOpen(false)}
                      className="text-xs text-slate-400 hover:text-white"
                    >
                      Close
                    </button>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-slate-800/70">
                    {notifications.length === 0 ? (
                      <p className="p-4 text-xs text-slate-400 text-center">
                        No notifications yet.
                      </p>
                    ) : (
                      notifications.map((n, idx) => (
                        <div key={n.id || idx} className="p-3.5 hover:bg-slate-900/60">
                          <p className="text-xs font-medium text-cyan-400">
                            {n.title || n.type || n.severity || 'Alert'}
                          </p>
                          <p className="text-xs text-slate-300 mt-1">
                            {n.message || n.description || JSON.stringify(n)}
                          </p>
                          {n.created_at && (
                            <p className="text-[10px] text-slate-500 mt-1">{n.created_at}</p>
                          )}
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="hidden sm:flex items-center gap-2 text-xs">
              <span
                className={`w-2 h-2 rounded-full ${
                  backendStatus === 'Connected'
                    ? 'bg-emerald-400'
                    : backendStatus === 'Offline'
                    ? 'bg-red-400'
                    : 'bg-amber-400'
                }`}
              />
              <span className="text-slate-400">{backendStatus}</span>
            </div>
          </div>
        </header>

        <div className="p-5 md:p-8 max-w-[1600px] mx-auto">
          {activePage === 'Overview' ? (
            <>
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
                <div>
                  <p className="text-sm text-slate-400">Welcome back, Manager</p>
                  <h1 className="text-2xl md:text-3xl font-bold mt-1">
                    Dashboard Overview
                  </h1>
                  <p className="text-sm text-slate-500 mt-2">
                    Live metrics from FastAPI and PostgreSQL.
                  </p>
                </div>

                <button
                  onClick={() => setActivePage('Projects')}
                  className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-3 rounded-lg transition"
                >
                  <Plus size={17} /> New Project
                </button>
              </div>

              {error && (
                <div className="mb-6 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
                  {error}
                </div>
              )}

              {/* Statistics */}
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-8">
                <StatCard
                  title="Total Projects"
                  value={totalProjects}
                  note={`${summary?.projects?.in_progress ?? 0} in progress`}
                  icon={FolderKanban}
                  color="cyan"
                />
                <StatCard
                  title="Total Tasks"
                  value={totalActiveTasks}
                  note={`${openTasks} open · ${completedTasks} completed`}
                  icon={Activity}
                  color="violet"
                />
                <StatCard
                  title="Completed Tasks"
                  value={completedTasks}
                  note={`${completedTasks} of ${totalActiveTasks} tasks · ${completionPct}%`}
                  icon={CircleCheck}
                  color="emerald"
                />
                <StatCard
                  title="Alerts"
                  value={notifications.length}
                  note={`${activities.length} agent activities recorded`}
                  icon={AlertTriangle}
                  color="amber"
                />
              </div>

              {/* Project and agent sections */}
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 mb-8">
                <section className="xl:col-span-2 bg-[#0c1424] border border-slate-800 rounded-xl p-5">
                  <div className="flex items-center justify-between mb-6">
                    <div>
                      <h3 className="font-semibold">Project Progress</h3>
                      <p className="text-xs text-slate-500 mt-1">Live projects from database</p>
                    </div>
                    <button
                      onClick={() => setActivePage('Projects')}
                      className="text-xs text-cyan-400 hover:text-cyan-300"
                    >
                      View all <ArrowUpRight size={14} className="inline" />
                    </button>
                  </div>

                  {projects.length === 0 ? (
                    <p className="text-sm text-slate-500 py-6">
                      No projects in the database yet. Go to Projects to create your first one.
                    </p>
                  ) : (
                    <div className="space-y-6">
                      {projects.slice(0, 5).map(project => {
                        const progress = project.progress_percent ?? project.progress ?? (project.status === 'completed' ? 100 : 0)
                        return (
                          <div key={project.id}>
                            <div className="flex justify-between gap-3 mb-2">
                              <div>
                                <p className="text-sm font-medium">{project.name || project.title}</p>
                                <p className="text-xs text-slate-500 mt-1">
                                  {project.description || 'Active project'}
                                </p>
                              </div>
                              <div className="text-right">
                                <p className="text-sm font-semibold">{progress}%</p>
                                <p className="text-xs text-slate-500">
                                  {project.completed_task_count ?? 0}/{project.task_count ?? 0} tasks completed · {project.status || 'active'}
                                </p>
                              </div>
                            </div>
                            <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                              <div
                                className="h-full rounded-full bg-cyan-400"
                                style={{ width: `${progress}%` }}
                              />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  )}
                </section>

                {/* Agent panel */}
                <section className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
                  <div className="flex items-center justify-between mb-5">
                    <div>
                      <h3 className="font-semibold">AI Agent Centre</h3>
                      <p className="text-xs text-slate-500 mt-1">
                        {backendStatus === 'Connected' ? 'Connected to backend' : 'Backend offline'}
                      </p>
                    </div>
                    <Bot className="text-cyan-400" size={21} />
                  </div>

                  <div className="space-y-4">
                    {defaultAgents.map(agent => {
                      const Icon = agent.icon
                      const count = activities.filter(a =>
                        (a.agent_name || '').toLowerCase().includes(agent.key)
                      ).length
                      return (
                        <div key={agent.name} className="flex items-start gap-3">
                          <div className="w-9 h-9 rounded-lg bg-slate-800 flex items-center justify-center text-cyan-400 shrink-0">
                            <Icon size={18} />
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="text-xs font-medium">{agent.name}</p>
                            <p className="text-[10px] text-slate-500 mt-1">{agent.detail}</p>
                            <span className="text-[10px] mt-2 inline-block text-emerald-400">
                              ● {backendStatus === 'Connected' ? `Ready (${count} runs)` : 'Offline'}
                            </span>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </section>
              </div>

              {/* Recent tasks */}
              <section className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
                <div className="flex items-center justify-between mb-5">
                  <div>
                    <h3 className="font-semibold">Recent Tasks</h3>
                    <p className="text-xs text-slate-500 mt-1">Latest database tasks</p>
                  </div>
                  <button onClick={() => setActivePage('Tasks')} className="text-xs text-cyan-400">
                    View all <ArrowUpRight size={14} className="inline" />
                  </button>
                </div>

                {tasks.length === 0 ? (
                  <p className="text-sm text-slate-500 py-4">
                    No tasks in the database yet.
                  </p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left min-w-[600px]">
                      <thead>
                        <tr className="text-xs text-slate-500 border-b border-slate-800">
                          <th className="py-3 font-medium">Task</th>
                          <th className="py-3 font-medium">Project</th>
                          <th className="py-3 font-medium">Priority</th>
                          <th className="py-3 font-medium">Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {tasks.slice(0, 6).map(task => (
                          <tr key={task.id} className="border-b border-slate-800/70 last:border-0">
                            <td className="py-4 text-sm">{task.title}</td>
                            <td className="py-4 text-xs text-slate-400">
                              {projectMap[task.project_id] || `Project #${task.project_id ?? '-'}`}
                            </td>
                            <td className="py-4">
                              <span className="text-xs text-slate-300">{task.priority || 'medium'}</span>
                            </td>
                            <td className="py-4">
                              <span className="text-xs px-2 py-1 rounded-md bg-cyan-500/10 text-cyan-400">
                                {task.status || 'pending'}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          ) : activePage === 'Projects' ? (
            <ProjectsPage projects={projects} employees={employees} onRefresh={loadOverview} />
          ) : activePage === 'Employees' ? (
            <EmployeesPage employees={employees} onRefresh={loadOverview} />
          ) : activePage === 'Tasks' ? (
            <TasksPage tasks={tasks} projects={projects} employees={employees} currentUser={currentUser} onRefresh={loadOverview} />
          ) : activePage === 'Availability & Leave' ? (
            <AvailabilityPage employees={employees} currentUser={currentUser} />
          ) : ['Task Allocation', 'Progress Monitoring', 'Monitoring', 'Performance + SHAP', 'Decision', 'Action Executor', 'RAG', 'AI Orchestration'].includes(activePage) ? (
            <AgentPage type={activePage === 'AI Orchestration' ? 'Orchestration' : activePage} tasks={tasks} projects={projects} employees={employees} onRefresh={loadOverview} />
          ) : activePage === 'Knowledge Centre' ? (
            <KnowledgeCentrePage />
          ) : activePage === 'AI Agents' ? (
            <AIAgentsPage tasks={tasks} projects={projects} employees={employees} onRefresh={loadOverview} />
          ) : activePage === 'Reports' ? (
            <ReportsPage summary={summary} activities={activities} onRefresh={loadOverview} loading={loading} />
          ) : (
            <SettingsPage />
          )}

          {/* Footer */}
          <footer className="flex flex-col sm:flex-row justify-between gap-2 text-xs text-slate-600 mt-8 pb-4">
            <span>Agentic AI Work Management System</span>
            <span className="flex items-center gap-2">
              <Zap size={13} className="text-cyan-400" />
              Intelligent workflow management
            </span>
          </footer>
        </div>
      </main>
      <EmployeeLoginModal
        open={authModalOpen}
        currentUser={currentUser}
        onClose={() => setAuthModalOpen(false)}
        onSwitchUser={handleSwitchUser}
      />
    </div>
  )
}

function StatCard({ title, value, note, icon: Icon, color }) {
  const styles = {
    cyan: 'bg-cyan-500/10 text-cyan-400',
    violet: 'bg-violet-500/10 text-violet-400',
    emerald: 'bg-emerald-500/10 text-emerald-400',
    amber: 'bg-amber-500/10 text-amber-400',
  }

  return (
    <div className="bg-[#0c1424] border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-xs text-slate-400">{title}</p>
          <h2 className="text-3xl font-bold mt-3">{value}</h2>
          <p className="text-xs text-slate-500 mt-2">{note}</p>
        </div>
        <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${styles[color]}`}>
          <Icon size={20} />
        </div>
      </div>
    </div>
  )
}

export default App
