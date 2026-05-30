import { useNavigate } from "react-router-dom"
import type { SlowQuery, DataSourceType } from "@/types"

const SOURCE_COLORS: Record<DataSourceType, string> = {
  mysql: "bg-blue-500",
  redis: "bg-red-500",
  elasticsearch: "bg-amber-500",
}

const SOURCE_LABELS: Record<DataSourceType, string> = {
  mysql: "MySQL",
  redis: "Redis",
  elasticsearch: "ES",
}

function formatMs(ms: number) {
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)}s`
  return `${ms.toFixed(0)}ms`
}

function truncateQuery(text: string, maxLen = 80) {
  if (text.length <= maxLen) return text
  return text.slice(0, maxLen) + "..."
}

export default function QueryTable({
  queries,
  total,
  page,
  onPageChange,
}: {
  queries: SlowQuery[]
  total: number
  page: number
  onPageChange: (p: number) => void
}) {
  const navigate = useNavigate()
  const totalPages = Math.ceil(total / 20)

  return (
    <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 shadow-lg backdrop-blur-sm overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-800/60 flex items-center justify-between">
        <h3 className="text-sm font-medium text-slate-400">最近慢查询</h3>
        <span className="text-xs text-slate-600">共 {total} 条</span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-800/40">
              <th className="px-5 py-3 text-left text-xs text-slate-600 font-medium">来源</th>
              <th className="px-5 py-3 text-left text-xs text-slate-600 font-medium">查询语句</th>
              <th className="px-5 py-3 text-right text-xs text-slate-600 font-medium">耗时</th>
              <th className="px-5 py-3 text-left text-xs text-slate-600 font-medium">主机</th>
              <th className="px-5 py-3 text-left text-xs text-slate-600 font-medium">时间</th>
            </tr>
          </thead>
          <tbody>
            {queries.map((q) => (
              <tr
                key={q.id}
                onClick={() => navigate(`/detail/${q.id}`)}
                className="border-b border-slate-800/20 cursor-pointer
                  transition-all duration-200 hover:bg-slate-800/30 hover:shadow-[inset_0_0_0_1px_rgba(56,189,248,0.1)]"
              >
                <td className="px-5 py-3">
                  <span className="inline-flex items-center gap-1.5">
                    <span className={`w-1.5 h-1.5 rounded-full ${SOURCE_COLORS[q.source]}`} />
                    <span className="text-xs text-slate-400">{SOURCE_LABELS[q.source]}</span>
                  </span>
                </td>
                <td className="px-5 py-3 max-w-xs">
                  <code
                    className="text-xs text-slate-300 font-mono"
                    style={{ fontFamily: "'JetBrains Mono', monospace" }}
                  >
                    {truncateQuery(q.query_text)}
                  </code>
                </td>
                <td className="px-5 py-3 text-right">
                  <span
                    className={`text-xs font-semibold ${
                      q.execution_time_ms >= 5000
                        ? "text-red-400"
                        : q.execution_time_ms >= 1000
                        ? "text-amber-400"
                        : "text-slate-400"
                    }`}
                    style={{ fontFamily: "'JetBrains Mono', monospace" }}
                  >
                    {formatMs(q.execution_time_ms)}
                  </span>
                </td>
                <td className="px-5 py-3 text-xs text-slate-500">{q.host}</td>
                <td className="px-5 py-3 text-xs text-slate-600">
                  {new Date(q.timestamp).toLocaleString()}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="px-5 py-3 border-t border-slate-800/60 flex items-center justify-center gap-2">
          <button
            onClick={() => onPageChange(Math.max(1, page - 1))}
            disabled={page <= 1}
            className="px-3 py-1 text-xs rounded bg-slate-800 text-slate-400 hover:bg-slate-700 disabled:opacity-40"
          >
            上一页
          </button>
          <span className="text-xs text-slate-600">
            {page} / {totalPages}
          </span>
          <button
            onClick={() => onPageChange(Math.min(totalPages, page + 1))}
            disabled={page >= totalPages}
            className="px-3 py-1 text-xs rounded bg-slate-800 text-slate-400 hover:bg-slate-700 disabled:opacity-40"
          >
            下一页
          </button>
        </div>
      )}
    </div>
  )
}
