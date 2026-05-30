export type DataSourceType = "mysql" | "redis" | "elasticsearch"

export interface SlowQuery {
  id: string
  source: DataSourceType
  query_text: string
  execution_time_ms: number
  timestamp: string
  host: string
  database: string
  extra: Record<string, unknown>
}

export interface CorrelationGroup {
  id: string
  queries: SlowQuery[]
  bottleneck_query_id: string
  total_time_ms: number
  correlation_reason: string
}

export interface TopologyNode {
  id: string
  type: "app" | "mysql" | "redis" | "elasticsearch"
  label: string
  slow_query_count: number
  avg_time_ms: number
  max_time_ms: number
}

export interface TopologyEdge {
  source: string
  target: string
  weight: number
  max_time_ms: number
  is_bottleneck: boolean
}

export interface TopologyData {
  nodes: TopologyNode[]
  edges: TopologyEdge[]
  bottleneck_path: string[]
}

export interface SourceStats {
  count: number
  avg_ms: number
  p99_ms: number
}

export interface DashboardStats {
  mysql: SourceStats
  redis: SourceStats
  elasticsearch: SourceStats
}

export interface TrendPoint {
  timestamp: string
  mysql_count: number
  redis_count: number
  es_count: number
}

export interface PaginatedResult<T> {
  items: T[]
  total: number
}

export type RecommendationSeverity = "high" | "medium" | "low"
export type RecommendationType = "mysql" | "redis" | "elasticsearch"

export interface Recommendation {
  id: string
  type: RecommendationType
  category: string
  title: string
  severity: RecommendationSeverity
  severity_score: number
  suggestions: string[]
  pattern: string
  stats: Record<string, unknown>
}
