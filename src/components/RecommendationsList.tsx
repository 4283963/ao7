import { Lightbulb, AlertTriangle, Database, Server, Search } from "lucide-react"
import type { Recommendation, RecommendationType } from "@/types"

const SEVERITY_STYLES: Record<string, { bg: string; border: string; icon: string }> = {
  high: {
    bg: "bg-red-500/5",
    border: "border-red-500/30",
    icon: "text-red-400",
  },
  medium: {
    bg: "bg-amber-500/5",
    border: "border-amber-500/30",
    icon: "text-amber-400",
  },
  low: {
    bg: "bg-blue-500/5",
    border: "border-blue-500/30",
    icon: "text-blue-400",
  },
}

const TYPE_ICON: Record<RecommendationType, typeof Database> = {
  mysql: Database,
  redis: Server,
  elasticsearch: Search,
}

const SEVERITY_LABELS: Record<string, string> = {
  high: "高优先级",
  medium: "中优先级",
  low: "建议",
}

export default function RecommendationsList({ recommendations }: { recommendations: Recommendation[] }) {
  if (!recommendations || recommendations.length === 0) {
    return (
      <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-8 text-center">
        <Lightbulb className="w-10 h-10 text-slate-700 mx-auto mb-3" />
        <p className="text-sm text-slate-500">暂无优化建议</p>
        <p className="text-xs text-slate-700 mt-1">系统运行状态良好</p>
      </div>
    )
  }

  return (
    <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 shadow-lg backdrop-blur-sm">
      <div className="px-5 py-4 border-b border-slate-800/60 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Lightbulb className="w-4 h-4 text-amber-400" />
          <h3 className="text-sm font-medium text-slate-400">智能优化建议</h3>
        </div>
        <span className="text-xs text-slate-600">{recommendations.length} 条建议</span>
      </div>

      <div className="divide-y divide-slate-800/40">
        {recommendations.map((rec) => {
          const style = SEVERITY_STYLES[rec.severity] || SEVERITY_STYLES.low
          const Icon = TYPE_ICON[rec.type] || Database
          const count = (rec.stats?.count ?? rec.stats?.slow_query_count ?? rec.stats?.slow_count ?? 0) as number
          const avgTime = (rec.stats?.avg_time_ms ?? 0) as number

          return (
            <div key={rec.id} className={`p-5 ${style.bg} transition-colors`}>
              <div className="flex items-start gap-3">
                <div className="flex-shrink-0 p-2 rounded-lg bg-slate-800/60">
                  <Icon className={`w-4 h-4 ${style.icon}`} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2">
                    <h4 className="text-sm font-semibold text-slate-200">{rec.title}</h4>
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-medium ${style.bg} ${style.icon} border ${style.border}`}
                    >
                      {SEVERITY_LABELS[rec.severity]}
                    </span>
                  </div>

                  <div className="flex items-center gap-4 mb-3 text-xs text-slate-500">
                    <span>
                      {count > 0 && `出现 ${count} 次`}
                      {count > 0 && avgTime > 0 && " · "}
                      {avgTime > 0 && `平均 ${avgTime.toFixed(0)}ms`}
                    </span>
                    <span className="text-slate-600">#{rec.category}</span>
                  </div>

                  <div className="space-y-1.5">
                    {rec.suggestions.map((suggestion, idx) => (
                      <div key={idx} className="flex items-start gap-2">
                        <AlertTriangle className="w-3.5 h-3.5 text-sky-400 flex-shrink-0 mt-0.5" />
                        <span className="text-sm text-slate-300">{suggestion}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
