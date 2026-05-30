import { create } from "zustand"
import type { DashboardStats, TrendPoint, SlowQuery, TopologyData, CorrelationGroup, Recommendation } from "@/types"
import * as api from "@/utils/api"

interface AppState {
  stats: DashboardStats | null
  trend: TrendPoint[]
  queries: SlowQuery[]
  queriesTotal: number
  queriesPage: number
  queriesSource: string
  topology: TopologyData | null
  correlations: CorrelationGroup[]
  recommendations: Recommendation[]
  selectedNodeId: string | null
  loading: boolean

  loadStats: () => Promise<void>
  loadTrend: (hours?: number) => Promise<void>
  loadQueries: (source?: string, page?: number) => Promise<void>
  loadTopology: () => Promise<void>
  loadCorrelations: (page?: number) => Promise<void>
  loadRecommendations: (limit?: number) => Promise<void>
  triggerCollect: () => Promise<void>
  setSelectedNodeId: (id: string | null) => void
}

export const useStore = create<AppState>((set, get) => ({
  stats: null,
  trend: [],
  queries: [],
  queriesTotal: 0,
  queriesPage: 1,
  queriesSource: "",
  topology: null,
  correlations: [],
  recommendations: [],
  selectedNodeId: null,
  loading: false,

  loadStats: async () => {
    const stats = await api.fetchStats()
    set({ stats })
  },

  loadTrend: async (hours = 24) => {
    const trend = await api.fetchTrend(hours)
    set({ trend })
  },

  loadQueries: async (source, page) => {
    const s = source ?? get().queriesSource
    const p = page ?? get().queriesPage
    const result = await api.fetchQueries(s, p)
    set({ queries: result.items, queriesTotal: result.total, queriesPage: p, queriesSource: s })
  },

  loadTopology: async () => {
    const topology = await api.fetchTopology()
    set({ topology })
  },

  loadCorrelations: async (page = 1) => {
    const result = await api.fetchCorrelations(page)
    set({ correlations: result.items })
  },

  loadRecommendations: async (limit = 10) => {
    const recommendations = await api.fetchRecommendations(limit)
    set({ recommendations })
  },

  triggerCollect: async () => {
    set({ loading: true })
    try {
      await api.triggerCollect()
      await Promise.all([
        get().loadStats(),
        get().loadTrend(),
        get().loadQueries(),
        get().loadTopology(),
        get().loadRecommendations(),
      ])
    } finally {
      set({ loading: false })
    }
  },

  setSelectedNodeId: (id) => set({ selectedNodeId: id }),
}))
