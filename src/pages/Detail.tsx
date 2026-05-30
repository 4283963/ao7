import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { ArrowLeft, Clock, Server, Database, Link } from "lucide-react"
import { fetchQuery, fetchCorrelations } from "@/utils/api"
import type { SlowQuery, CorrelationGroup } from "@/types"

const SOURCE_LABELS: Record<string, { label: string; color: string; bg: string }> = {
  mysql: { label: "MySQL", color: "text-blue-400", bg: "bg-blue-500/10 border-blue-500/20" },
  redis: { label: "Redis", color: "text-red-400", bg: "bg-red-500/10 border-red-500/20" },
  elasticsearch: { label: "Elasticsearch", color: "text-amber-400", bg: "bg-amber-500/10 border-amber-500/20" },
}

function formatMs(ms: number) {
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)}s`
  return `${ms.toFixed(0)}ms`
}

export default function Detail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [query, setQuery] = useState<SlowQuery | null>(null)
  const [correlations, setCorrelations] = useState<CorrelationGroup[]>([])
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<"info" | "correlation">("info")

  useEffect(() => {
    if (!id) return
    setLoading(true)
    Promise.all([fetchQuery(id), fetchCorrelations()])
      .then(([q, corr]) => {
        setQuery(q)
        setCorrelations(
          corr.items.filter((g) => g.queries.some((sq) => sq.id === id))
        )
      })
      .finally(() => setLoading(false))
  }, [id])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-sm text-slate-500 animate-pulse">加载中...</div>
      </div>
    )
  }

  if (!query) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <p className="text-sm text-slate-400">查询未找到</p>
          <button
            onClick={() => navigate("/")}
            className="mt-2 text-xs text-sky-400 hover:underline"
          >
            返回首页
          </button>
        </div>
      </div>
    )
  }

  const cfg = SOURCE_LABELS[query.source] || SOURCE_LABELS.mysql

  return (
    <div className="p-6 space-y-5 max-w-4xl">
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate(-1)}
          className="p-2 rounded-lg hover:bg-slate-800/60 text-slate-500 hover:text-slate-300 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
        </button>
        <div>
          <h1 className="text-lg font-semibold text-white">慢查询详情</h1>
          <p className="text-xs text-slate-500">{query.id}</p>
        </div>
      </div>

      <div className={`rounded-xl border p-5 ${cfg.bg}`}>
        <div className="flex items-center justify-between">
          <span className={`text-sm font-semibold ${cfg.color}`}>{cfg.label}</span>
          <span
            className={`text-2xl font-bold ${query.execution_time_ms >= 5000 ? "text-red-400" : query.execution_time_ms >= 1000 ? "text-amber-400" : "text-slate-300"}`}
            style={{ fontFamily: "'JetBrains Mono', monospace" }}
          >
            {formatMs(query.execution_time_ms)}
          </span>
        </div>
      </div>

      <div className="flex gap-1 border-b border-slate-800/60">
        <button
          onClick={() => setActiveTab("info")}
          className={`px-4 py-2 text-sm transition-colors ${
            activeTab === "info" ? "text-sky-400 border-b-2 border-sky-400" : "text-slate-500 hover:text-slate-300"
          }`}
        >
          基本信息
        </button>
        <button
          onClick={() => setActiveTab("correlation")}
          className={`px-4 py-2 text-sm transition-colors ${
            activeTab === "correlation" ? "text-sky-400 border-b-2 border-sky-400" : "text-slate-500 hover:text-slate-300"
          }`}
        >
          关联链路 ({correlations.length})
        </button>
      </div>

      {activeTab === "info" && (
        <div className="space-y-4">
          <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-5">
            <h3 className="text-xs text-slate-500 uppercase tracking-wider mb-3">原始查询语句</h3>
            <pre
              className="text-sm text-slate-200 whitespace-pre-wrap break-all bg-slate-950/50 rounded-lg p-4 border border-slate-800/40 overflow-auto max-h-60"
              style={{ fontFamily: "'JetBrains Mono', monospace" }}
            >
              {query.query_text}
            </pre>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-4">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mb-2">
                <Clock className="w-3 h-3" /> 执行时间
              </div>
              <div className="text-sm text-slate-200" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                {new Date(query.timestamp).toLocaleString()}
              </div>
            </div>
            <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-4">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mb-2">
                <Server className="w-3 h-3" /> 主机
              </div>
              <div className="text-sm text-slate-200">{query.host}</div>
            </div>
            <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-4">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 mb-2">
                <Database className="w-3 h-3" /> 数据库
              </div>
              <div className="text-sm text-slate-200">{query.database}</div>
            </div>
          </div>

          {Object.keys(query.extra).length > 0 && (
            <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-5">
              <h3 className="text-xs text-slate-500 uppercase tracking-wider mb-3">额外信息</h3>
              <pre
                className="text-xs text-slate-400 whitespace-pre-wrap"
                style={{ fontFamily: "'JetBrains Mono', monospace" }}
              >
                {JSON.stringify(query.extra, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}

      {activeTab === "correlation" && (
        <div className="space-y-3">
          {correlations.length === 0 ? (
            <div className="text-center py-10 text-sm text-slate-500">
              暂无关联链路数据
            </div>
          ) : (
            correlations.map((cg) => (
              <div
                key={cg.id}
                className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-5"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Link className="w-4 h-4 text-sky-400" />
                    <span className="text-sm font-medium text-slate-300">{cg.correlation_reason}</span>
                  </div>
                  <span className="text-xs text-red-400 font-semibold" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
                    总耗时 {formatMs(cg.total_time_ms)}
                  </span>
                </div>
                <div className="space-y-2">
                  {cg.queries.map((q, idx) => (
                    <div
                      key={q.id}
                      className={`rounded-lg p-3 text-xs border ${
                        q.id === cg.bottleneck_query_id
                          ? "bg-red-500/5 border-red-500/20"
                          : "bg-slate-900/40 border-slate-800/40"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-slate-400">
                          #{idx + 1} · {q.source.toUpperCase()}
                          {q.id === cg.bottleneck_query_id && (
                            <span className="ml-2 text-red-400 font-semibold">⚠ 瓶颈</span>
                          )}
                        </span>
                        <span
                          className={q.id === cg.bottleneck_query_id ? "text-red-400 font-semibold" : "text-slate-500"}
                          style={{ fontFamily: "'JetBrains Mono', monospace" }}
                        >
                          {formatMs(q.execution_time_ms)}
                        </span>
                      </div>
                      <code
                        className="text-slate-500 line-clamp-1"
                        style={{ fontFamily: "'JetBrains Mono', monospace" }}
                      >
                        {q.query_text.slice(0, 120)}
                      </code>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}
