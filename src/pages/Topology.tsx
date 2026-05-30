import { useEffect, useState } from "react"
import { useStore } from "@/store"
import TopologyGraph from "@/components/TopologyGraph"
import NodeDetailPanel from "@/components/NodeDetailPanel"
import type { TopologyNode } from "@/types"
import { GitBranch, Maximize2 } from "lucide-react"

export default function Topology() {
  const topology = useStore((s) => s.topology)
  const loadTopology = useStore((s) => s.loadTopology)
  const [selectedNode, setSelectedNode] = useState<TopologyNode | null>(null)
  const [isFullscreen, setIsFullscreen] = useState(false)

  useEffect(() => {
    loadTopology()
  }, [loadTopology])

  return (
    <div className={`flex flex-col ${isFullscreen ? "fixed inset-0 z-50 bg-[#0a0f1e]" : "h-full"}`}>
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800/60">
        <div className="flex items-center gap-3">
          <GitBranch className="w-5 h-5 text-sky-400" />
          <div>
            <h1 className="text-lg font-semibold text-white">请求链路拓扑图</h1>
            <p className="text-xs text-slate-500">可视化展示请求从应用到数据库的瓶颈路径</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-3 mr-4">
            <span className="flex items-center gap-1.5 text-xs text-slate-500">
              <span className="w-2 h-2 rounded-full bg-sky-400" /> 应用
            </span>
            <span className="flex items-center gap-1.5 text-xs text-slate-500">
              <span className="w-2 h-2 rounded-full bg-blue-500" /> MySQL
            </span>
            <span className="flex items-center gap-1.5 text-xs text-slate-500">
              <span className="w-2 h-2 rounded-full bg-red-500" /> Redis
            </span>
            <span className="flex items-center gap-1.5 text-xs text-slate-500">
              <span className="w-2 h-2 rounded-full bg-amber-500" /> ES
            </span>
            <span className="flex items-center gap-1.5 text-xs text-slate-500">
              <span className="w-3 h-0.5 bg-red-400 rounded" /> 瓶颈路径
            </span>
          </div>
          <button
            onClick={() => setIsFullscreen(!isFullscreen)}
            className="p-2 rounded-lg hover:bg-slate-800/60 text-slate-500 hover:text-slate-300 transition-colors"
          >
            <Maximize2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="flex-1 relative overflow-hidden">
        {topology && topology.nodes.length > 0 ? (
          <>
            <TopologyGraph
              data={topology}
              onNodeClick={(node) => setSelectedNode(node)}
            />
            {selectedNode && (
              <NodeDetailPanel node={selectedNode} onClose={() => setSelectedNode(null)} />
            )}
          </>
        ) : (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <GitBranch className="w-12 h-12 text-slate-700 mx-auto mb-3" />
              <p className="text-sm text-slate-500">暂无拓扑数据</p>
              <p className="text-xs text-slate-700 mt-1">点击左侧"手动采集"获取数据</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
