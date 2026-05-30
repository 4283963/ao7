import { useEffect } from "react"
import { useStore } from "@/store"
import StatsCards from "@/components/StatsCards"
import TrendChart from "@/components/TrendChart"
import QueryTable from "@/components/QueryTable"
import RecommendationsList from "@/components/RecommendationsList"

export default function Dashboard() {
  const stats = useStore((s) => s.stats)
  const trend = useStore((s) => s.trend)
  const queries = useStore((s) => s.queries)
  const queriesTotal = useStore((s) => s.queriesTotal)
  const queriesPage = useStore((s) => s.queriesPage)
  const recommendations = useStore((s) => s.recommendations)
  const loadStats = useStore((s) => s.loadStats)
  const loadTrend = useStore((s) => s.loadTrend)
  const loadQueries = useStore((s) => s.loadQueries)
  const loadRecommendations = useStore((s) => s.loadRecommendations)

  useEffect(() => {
    loadStats()
    loadTrend()
    loadQueries()
    loadRecommendations()
  }, [loadStats, loadTrend, loadQueries, loadRecommendations])

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-white">慢查询分析看板</h1>
          <p className="text-xs text-slate-500 mt-1">实时监控 MySQL / Redis / Elasticsearch 慢查询</p>
        </div>
      </div>

      <StatsCards stats={stats} />

      <RecommendationsList recommendations={recommendations} />

      <TrendChart data={trend} />

      <QueryTable
        queries={queries}
        total={queriesTotal}
        page={queriesPage}
        onPageChange={(p) => loadQueries(undefined, p)}
      />
    </div>
  )
}
