const API_BASE = "/api"

async function fetchJSON<T>(url: string): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`)
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export async function fetchStats() {
  return fetchJSON<import("@/types").DashboardStats>("/stats")
}

export async function fetchTrend(hours = 24) {
  return fetchJSON<import("@/types").TrendPoint[]>(`/trend?hours=${hours}`)
}

export async function fetchQueries(source?: string, page = 1, limit = 20) {
  const params = new URLSearchParams()
  if (source) params.set("source", source)
  params.set("page", String(page))
  params.set("limit", String(limit))
  return fetchJSON<import("@/types").PaginatedResult<import("@/types").SlowQuery>>(`/queries?${params}`)
}

export async function fetchQuery(id: string) {
  return fetchJSON<import("@/types").SlowQuery>(`/queries/${id}`)
}

export async function fetchTopology() {
  return fetchJSON<import("@/types").TopologyData>("/topology")
}

export async function fetchCorrelations(page = 1, limit = 20) {
  return fetchJSON<import("@/types").PaginatedResult<import("@/types").CorrelationGroup>>(
    `/correlations?page=${page}&limit=${limit}`
  )
}

export async function triggerCollect() {
  const res = await fetch(`${API_BASE}/collect/trigger`, { method: "POST" })
  return res.json()
}

export async function fetchRecommendations(limit = 10) {
  return fetchJSON<import("@/types").Recommendation[]>(`/advisor/recommendations?limit=${limit}`)
}
