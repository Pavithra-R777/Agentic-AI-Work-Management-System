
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
  Clock3,
  CircleCheck,
  AlertTriangle,
  Activity,
  Menu,
  Zap,
  TrendingUp,
  CalendarDays
} from 'lucide-react'

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Projects', icon: FolderKanban },
  { name: 'Tasks', icon: CheckSquare },
  { name: 'Employees', icon: Users },
  { name: 'AI Agents', icon: Bot },
  { name: 'Knowledge Centre', icon: BrainCircuit },
  { name: 'Reports', icon: FileText },
]

const projects = [
  { name: 'College Website Development', team: '5 members', progress: 78, status: 'On Track', color: 'cyan' },
  { name: 'Student Management System', team: '4 members', progress: 52, status: 'In Progress', color: 'violet' },
  { name: 'AI Research Portal', team: '3 members', progress: 35, status: 'At Risk', color: 'amber' },
]

const tasks = [
  { title: 'Design dashboard interface', project: 'College Website', priority: 'High', status: 'In Progress' },
  { title: 'Develop authentication module', project: 'Student Management', priority: 'Medium', status: 'Pending' },
  { title: 'Prepare AI model evaluation', project: 'AI Research Portal', priority: 'High', status: 'Completed' },
  { title: 'Review project documentation', project: 'College Website', priority: 'Low', status: 'In Progress' },
]

const agents = [
  { name: 'Task Allocation Agent', detail: 'Evaluating employee-task matching', state: 'Active', icon: Users },
  { name: 'Monitoring Agent', detail: 'Monitoring task progress and anomalies', state: 'Active', icon: Activity },
  { name: 'Performance Agent', detail: 'Performance analysis using Random Forest', state: 'Ready', icon: TrendingUp },
  { name: 'RAG Knowledge Agent', detail: 'Knowledge retrieval system', state: 'Ready', icon: BrainCircuit },
]

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [backendStatus, setBackendStatus] = useState('Checking...')
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    fetch('http://127.0.0.1:8000/health')
      .then(response => {
        if (!response.ok) throw new Error('Backend unavailable')
        return response.json()
      })
      .then(() => setBackendStatus('Connected'))
      .catch(() => setBackendStatus('Offline'))
  }, [])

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
            {navigation.map(item => {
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
            className="w-full flex items-center gap-3 px-3 py-3 text-sm text-slate-400 hover:text-white"
          >
            <Settings size={18} /> Settings
          </button>

          <div className="border-t border-slate-800 pt-4 mt-3 flex items-center gap-3 px-2">
            <div className="w-9 h-9 rounded-full bg-violet-500/20 text-violet-300 flex items-center justify-center font-semibold">
              M
            </div>
            <div>
              <p className="text-sm font-medium">Manager</p>
              <p className="text-xs text-slate-500">Administrator</p>
            </div>
            <ChevronDown size={16} className="ml-auto text-slate-500" />
          </div>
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

            <button className="relative text-slate-400 hover:text-white">
              <Bell size={19} />
              <span className="absolute -top-1 -right-1 w-2 h-2 bg-cyan-400 rounded-full" />
            </button>

            <div className="hidden sm:flex items-center gap-2 text-xs">
              <span className={`w-2 h-2 rounded-full ${backendStatus === 'Connected' ? 'bg-emerald-400' : backendStatus === 'Offline' ? 'bg-red-400' : 'bg-amber-400'}`} />
              <span className="text-slate-400">{backendStatus}</span>
            </div>
          </div>
        </header>

        {/* Dashboard */}
        <div className="p-5 md:p-8 max-w-[1600px] mx-auto">

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
            <div>
              <p className="text-sm text-slate-400">Welcome back, Manager</p>
              <h1 className="text-2xl md:text-3xl font-bold mt-1">
                Dashboard Overview
              </h1>
              <p className="text-sm text-slate-500 mt-2">
                Here's what's happening across your workspace.
              </p>
            </div>

            <button className="flex items-center justify-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm px-4 py-3 rounded-lg transition">
              <Plus size={17} /> New Project
            </button>
          </div>

          {/* Statistics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-8">
            <StatCard title="Total Projects" value="12" note="Across all teams" icon={FolderKanban} color="cyan" />
            <StatCard title="Active Tasks" value="48" note="Currently in progress" icon={Activity} color="violet" />
            <StatCard title="Completed Tasks" value="126" note="Overall completed" icon={CircleCheck} color="emerald" />
            <StatCard title="Pending Alerts" value="04" note="Requires attention" icon={AlertTriangle} color="amber" />
          </div>

          {/* Project and agent sections */}
          <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 mb-8">

            <section className="xl:col-span-2 bg-[#0c1424] border border-slate-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h3 className="font-semibold">Project Progress</h3>
                  <p className="text-xs text-slate-500 mt-1">Overview of active projects</p>
                </div>
                <button onClick={() => setActivePage('Projects')} className="text-xs text-cyan-400 hover:text-cyan-300">
                  View all <ArrowUpRight size={14} className="inline" />
                </button>
              </div>

              <div className="space-y-6">
                {projects.map(project => (
                  <div key={project.name}>
                    <div className="flex justify-between gap-3 mb-2">
                      <div>
                        <p className="text-sm font-medium">{project.name}</p>
                        <p className="text-xs text-slate-500 mt-1">{project.team}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-semibold">{project.progress}%</p>
                        <p className="text-xs text-slate-500">{project.status}</p>
                      </div>
                    </div>
                    <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${project.color === 'cyan' ? 'bg-cyan-400' : project.color === 'violet' ? 'bg-violet-400' : 'bg-amber-400'}`}
                        style={{ width: `${project.progress}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* Agent panel */}
            <section className="bg-[#0c1424] border border-slate-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-5">
                <div>
                  <h3 className="font-semibold">AI Agent Centre</h3>
                  <p className="text-xs text-slate-500 mt-1">Agent availability</p>
                </div>
                <Bot className="text-cyan-400" size={21} />
              </div>

              <div className="space-y-4">
                {agents.map(agent => {
                  const Icon = agent.icon
                  return (
                    <div key={agent.name} className="flex items-start gap-3">
                      <div className="w-9 h-9 rounded-lg bg-slate-800 flex items-center justify-center text-cyan-400 shrink-0">
                        <Icon size={18} />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-medium">{agent.name}</p>
                        <p className="text-[10px] text-slate-500 mt-1">{agent.detail}</p>
                        <span className={`text-[10px] mt-2 inline-block ${agent.state === 'Active' ? 'text-emerald-400' : 'text-slate-400'}`}>
                          ● {agent.state}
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
                <p className="text-xs text-slate-500 mt-1">Latest workspace activities</p>
              </div>
              <button onClick={() => setActivePage('Tasks')} className="text-xs text-cyan-400">
                View all <ArrowUpRight size={14} className="inline" />
              </button>
            </div>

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
                  {tasks.map(task => (
                    <tr key={task.title} className="border-b border-slate-800/70 last:border-0">
                      <td className="py-4 text-sm">{task.title}</td>
                      <td className="py-4 text-xs text-slate-400">{task.project}</td>
                      <td className="py-4">
                        <span className={`text-xs ${task.priority === 'High' ? 'text-red-400' : task.priority === 'Medium' ? 'text-amber-400' : 'text-slate-400'}`}>
                          {task.priority}
                        </span>
                      </td>
                      <td className="py-4">
                        <span className={`text-xs px-2 py-1 rounded-md ${task.status === 'Completed' ? 'bg-emerald-500/10 text-emerald-400' : task.status === 'In Progress' ? 'bg-cyan-500/10 text-cyan-400' : 'bg-amber-500/10 text-amber-400'}`}>
                          {task.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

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
