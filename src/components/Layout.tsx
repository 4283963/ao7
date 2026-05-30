import { NavLink, useLocation } from "react-router-dom"
import { LayoutDashboard, GitBranch, RefreshCw, Activity } from "lucide-react"
import { useStore } from "@/store"

const NAV_ITEMS = [
  { to: "/", icon: LayoutDashboard, label: "仪表盘" },
  { to: "/topology", icon: GitBranch, label: "拓扑图" },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const triggerCollect = useStore((s) => s.triggerCollect)
  const loading = useStore((s) => s.loading)

  return (
    <div className="flex h-screen bg-[#0a0f1e] text-slate-200 overflow-hidden">
      <aside className="w-56 flex-shrink-0 border-r border-slate-800/60 bg-[#0c1222] flex flex-col">
        <div className="px-5 py-5 flex items-center gap-2.5 border-b border-slate-800/60">
          <Activity className="w-6 h-6 text-sky-400" />
          <span className="font-semibold text-base tracking-tight text-white">SlowQuery</span>
        </div>

        <nav className="flex-1 py-4 px-3 space-y-1">
          {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-200 ${
                  isActive
                    ? "bg-sky-500/10 text-sky-400 font-medium"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/40"
                }`
              }
            >
              <Icon className="w-4.5 h-4.5" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="px-3 pb-4">
          <button
            onClick={triggerCollect}
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg text-sm
              bg-sky-500/10 text-sky-400 hover:bg-sky-500/20 transition-all duration-200
              disabled:opacity-50 disabled:cursor-not-allowed border border-sky-500/20"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            {loading ? "采集中..." : "手动采集"}
          </button>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto">
        {children}
      </main>
    </div>
  )
}
