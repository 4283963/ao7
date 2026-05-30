import { Database, Server, Search } from "lucide-react"
import type { DashboardStats, DataSourceType } from "@/types"

const SOURCE_CONFIG: Record<DataSourceType, { icon: typeof Database; color: string; label: string; glow: string }> = {
  mysql: { icon: Database, color: "text-blue-400", label: "MySQL", glow: "shadow-blue-500/20" },
  redis: { icon: Server, color: "text-red-400", label: "Redis", glow: "shadow-red-500/20" },
  elasticsearch: { icon: Search, color: "text-amber-400", label: "Elasticsearch", glow: "shadow-amber-500/20" },
}

function formatMs(ms: number) {
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)}s`
  return `${ms.toFixed(0)}ms`
}

export default function StatsCards({ stats }: { stats: DashboardStats | null }) {
  if (!stats) return null

  return (
    <div className="grid grid-cols-3 gap-4">
      {(Object.entries(SOURCE_CONFIG) as [DataSourceType, typeof SOURCE_CONFIG[DataSourceType]][]).map(
        ([key, cfg]) => {
          const s = stats[key]
          const Icon = cfg.icon
          return (
            <div
              key={key}
              className={`relative overflow-hidden rounded-xl bg-slate-900/60 border border-slate-800/60 p-5
                shadow-lg ${cfg.glow} backdrop-blur-sm`}
            >
              <div className="absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-slate-700/50 to-transparent" />
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2 mb-3">
                    <Icon className={`w-4 h-4 ${cfg.color}`} />
                    <span className="text-xs text-slate-500 uppercase tracking-wider font-medium">{cfg.label}</span>
                  </div>
                  <div className="text-3xl font-bold text-white tracking-tight mb-1" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                    {s.count}
                  </div>
                  <div className="text-xs text-slate-500">慢查询总数</div>
                </div>
                <div className="text-right space-y-1.5 pt-6">
                  <div>
                    <div className="text-[10px] text-slate-600 uppercase">平均</div>
                    <div className={`text-sm font-semibold ${cfg.color}`} style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                      {formatMs(s.avg_ms)}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-600 uppercase">P99</div>
                    <div className="text-sm font-semibold text-slate-300" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                      {formatMs(s.p99_ms)}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )
        }
      )}
    </div>
  )
}
