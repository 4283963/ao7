import { X, Clock, Database, AlertTriangle } from "lucide-react"
import type { TopologyNode } from "@/types"
import { useStore } from "@/store"

const TYPE_COLORS: Record<string, string> = {
  app: "text-sky-400 border-sky-500/30 bg-sky-500/5",
  mysql: "text-blue-400 border-blue-500/30 bg-blue-500/5",
  redis: "text-red-400 border-red-500/30 bg-red-500/5",
  elasticsearch: "text-amber-400 border-amber-500/30 bg-amber-500/5",
}

function formatMs(ms: number) {
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)}s`
  return `${ms.toFixed(0)}ms`
}

export default function NodeDetailPanel({ node, onClose }: { node: TopologyNode; onClose: () => void }) {
  const queries = useStore((s) => s.queries)
  const nodeQueries = queries.filter((q) => node.id.includes(q.host) || node.id.startsWith(q.source))

  return (
    <div className="absolute right-0 top-0 bottom-0 w-96 bg-[#0c1222]/95 backdrop-blur-xl border-l border-slate-800/60 shadow-2xl z-20 flex flex-col">
      <div className="px-5 py-4 border-b border-slate-800/60 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-200">节点详情</h3>
        <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-800/60 text-slate-500 hover:text-slate-300 transition-colors">
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        <div className={`rounded-lg border p-4 ${TYPE_COLORS[node.type] || "border-slate-700"}`}>
          <div className="text-sm font-semibold mb-1">{node.label}</div>
          <div className="text-xs opacity-70">类型：{node.type.toUpperCase()}</div>
        </div>

        <div className="space-y-3">
          <h4 className="text-xs text-slate-500 uppercase tracking-wider font-medium">统计指标</h4>
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg bg-slate-900/60 border border-slate-800/40 p-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mb-1">
                <AlertTriangle className="w-3 h-3" /> 慢查询数
              </div>
              <div className="text-lg font-bold text-white" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                {node.slow_query_count}
              </div>
            </div>
            <div className="rounded-lg bg-slate-900/60 border border-slate-800/40 p-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mb-1">
                <Clock className="w-3 h-3" /> 平均耗时
              </div>
              <div className="text-lg font-bold text-white" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                {formatMs(node.avg_time_ms)}
              </div>
            </div>
            <div className="rounded-lg bg-slate-900/60 border border-slate-800/40 p-3 col-span-2">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mb-1">
                <Database className="w-3 h-3" /> 最大耗时
              </div>
              <div className="text-lg font-bold text-red-400" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                {formatMs(node.max_time_ms)}
              </div>
            </div>
          </div>
        </div>

        {nodeQueries.length > 0 && (
          <div className="space-y-3">
            <h4 className="text-xs text-slate-500 uppercase tracking-wider font-medium">关联慢查询</h4>
            <div className="space-y-2">
              {nodeQueries.slice(0, 10).map((q) => (
                <div
                  key={q.id}
                  className="rounded-lg bg-slate-900/40 border border-slate-800/40 p-3 text-xs"
                >
                  <code
                    className="text-slate-300 line-clamp-2"
                    style={{ fontFamily: "'JetBrains Mono', monospace" }}
                  >
                    {q.query_text.slice(0, 100)}
                  </code>
                  <div className="mt-1.5 text-slate-600">
                    {formatMs(q.execution_time_ms)} · {new Date(q.timestamp).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
