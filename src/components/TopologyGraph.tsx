import { useEffect, useRef, useCallback } from "react"
import * as d3 from "d3"
import type { TopologyData, TopologyNode } from "@/types"

const NODE_COLORS: Record<string, string> = {
  app: "#38bdf8",
  mysql: "#3b82f6",
  redis: "#ef4444",
  elasticsearch: "#f59e0b",
}

interface SimNode extends d3.SimulationNodeDatum {
  id: string
  type: string
  label: string
  slow_query_count: number
  avg_time_ms: number
  max_time_ms: number
}

interface SimEdge extends d3.SimulationLinkDatum<SimNode> {
  weight: number
  max_time_ms: number
  is_bottleneck: boolean
}

export default function TopologyGraph({
  data,
  onNodeClick,
}: {
  data: TopologyData
  onNodeClick: (node: TopologyNode) => void
}) {
  const ref = useRef<SVGSVGElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  const handleClick = useCallback(
    (node: SimNode) => {
      onNodeClick({
        id: node.id,
        type: node.type as TopologyNode["type"],
        label: node.label,
        slow_query_count: node.slow_query_count,
        avg_time_ms: node.avg_time_ms,
        max_time_ms: node.max_time_ms,
      })
    },
    [onNodeClick]
  )

  useEffect(() => {
    if (!ref.current || !containerRef.current || data.nodes.length === 0) return

    const svg = d3.select(ref.current)
    svg.selectAll("*").remove()

    const containerWidth = containerRef.current.clientWidth
    const height = containerRef.current.clientHeight
    const width = containerWidth

    svg.attr("width", width).attr("height", height)

    const defs = svg.append("defs")

    const glowFilter = defs.append("filter").attr("id", "glow")
    glowFilter.append("feGaussianBlur").attr("stdDeviation", "4").attr("result", "coloredBlur")
    const feMerge = glowFilter.append("feMerge")
    feMerge.append("feMergeNode").attr("in", "coloredBlur")
    feMerge.append("feMergeNode").attr("in", "SourceGraphic")

    const bottleneckGlow = defs.append("filter").attr("id", "bottleneck-glow")
    bottleneckGlow.append("feGaussianBlur").attr("stdDeviation", "6").attr("result", "coloredBlur")
    const feMerge2 = bottleneckGlow.append("feMerge")
    feMerge2.append("feMergeNode").attr("in", "coloredBlur")
    feMerge2.append("feMergeNode").attr("in", "SourceGraphic")

    const nodes: SimNode[] = data.nodes.map((n) => ({ ...n }))
    const edges: SimEdge[] = data.edges.map((e) => ({
      source: e.source,
      target: e.target,
      weight: e.weight,
      max_time_ms: e.max_time_ms,
      is_bottleneck: e.is_bottleneck,
    }))

    const maxCount = Math.max(...nodes.map((n) => n.slow_query_count), 1)
    const radiusScale = d3.scaleSqrt().domain([1, maxCount]).range([20, 45])

    const simulation = d3
      .forceSimulation<SimNode>(nodes)
      .force(
        "link",
        d3
          .forceLink<SimNode, SimEdge>(edges)
          .id((d) => d.id)
          .distance(150)
      )
      .force("charge", d3.forceManyBody().strength(-400))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide().radius((d) => radiusScale((d as SimNode).slow_query_count) + 10))

    const g = svg.append("g")

    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.3, 3])
      .on("zoom", (event) => {
        g.attr("transform", event.transform)
      })
    svg.call(zoom)

    const linkGroup = g.append("g").attr("class", "links")

    const link = linkGroup
      .selectAll("line")
      .data(edges)
      .join("line")
      .attr("stroke", (d) => (d.is_bottleneck ? "#f87171" : "#334155"))
      .attr("stroke-width", (d) => (d.is_bottleneck ? 3 : Math.max(1, Math.min(d.weight / 5, 4))))
      .attr("stroke-opacity", (d) => (d.is_bottleneck ? 1 : 0.5))
      .attr("filter", (d) => (d.is_bottleneck ? "url(#bottleneck-glow)" : ""))

    const nodeGroup = g.append("g").attr("class", "nodes")

    const node = nodeGroup
      .selectAll<SVGGElement, SimNode>("g")
      .data(nodes)
      .join("g")
      .attr("cursor", "pointer")
      .on("click", (_, d) => handleClick(d))

    node
      .append("circle")
      .attr("r", (d) => radiusScale(d.slow_query_count))
      .attr("fill", (d) => {
        const color = NODE_COLORS[d.type] || "#64748b"
        return color + "22"
      })
      .attr("stroke", (d) => NODE_COLORS[d.type] || "#64748b")
      .attr("stroke-width", 2)
      .attr("filter", "url(#glow)")

    node
      .append("text")
      .attr("dy", "0.3em")
      .attr("text-anchor", "middle")
      .attr("fill", (d) => NODE_COLORS[d.type] || "#94a3b8")
      .attr("font-size", "10px")
      .attr("font-weight", "600")
      .attr("style", "pointer-events: none; user-select: none;")
      .text((d) => {
        const label = d.label
        if (label.length > 12) return label.slice(0, 12) + ".."
        return label
      })

    node
      .append("text")
      .attr("dy", (d) => radiusScale(d.slow_query_count) + 14)
      .attr("text-anchor", "middle")
      .attr("fill", "#64748b")
      .attr("font-size", "9px")
      .attr("style", "pointer-events: none; user-select: none;")
      .text((d) => `${d.slow_query_count} queries`)

    simulation.on("tick", () => {
      link
        .attr("x1", (d) => (d.source as SimNode).x ?? 0)
        .attr("y1", (d) => (d.source as SimNode).y ?? 0)
        .attr("x2", (d) => (d.target as SimNode).x ?? 0)
        .attr("y2", (d) => (d.target as SimNode).y ?? 0)

      node.attr("transform", (d) => `translate(${d.x ?? 0},${d.y ?? 0})`)
    })

    simulation.alpha(1).restart()

    return () => {
      simulation.stop()
    }
  }, [data, handleClick])

  return (
    <div ref={containerRef} className="w-full h-full relative">
      <svg ref={ref} className="w-full h-full" />
    </div>
  )
}
