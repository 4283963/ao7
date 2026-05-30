import { useEffect, useRef } from "react"
import * as d3 from "d3"
import type { TrendPoint } from "@/types"

const COLORS = {
  mysql: "#3b82f6",
  redis: "#ef4444",
  es: "#f59e0b",
}

export default function TrendChart({ data }: { data: TrendPoint[] }) {
  const ref = useRef<SVGSVGElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!ref.current || !containerRef.current || data.length === 0) return

    const svg = d3.select(ref.current)
    svg.selectAll("*").remove()

    const containerWidth = containerRef.current.clientWidth
    const margin = { top: 20, right: 20, bottom: 30, left: 45 }
    const width = containerWidth - margin.left - margin.right
    const height = 220 - margin.top - margin.bottom

    const g = svg
      .attr("width", containerWidth)
      .attr("height", 220)
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`)

    const x = d3
      .scalePoint<string>()
      .domain(data.map((d) => d.timestamp))
      .range([0, width])

    const maxVal = Math.max(
      d3.max(data, (d) => d.mysql_count) ?? 0,
      d3.max(data, (d) => d.redis_count) ?? 0,
      d3.max(data, (d) => d.es_count) ?? 0,
      1
    )

    const y = d3.scaleLinear().domain([0, maxVal]).range([height, 0]).nice()

    g.append("g")
      .attr("transform", `translate(0,${height})`)
      .call(d3.axisBottom(x).tickValues(data.filter((_, i) => i % 4 === 0).map((d) => d.timestamp)))
      .call((g) => g.select(".domain").remove())
      .call((g) => g.selectAll(".tick text").attr("fill", "#475569").style("font-size", "10px"))
      .call((g) => g.selectAll(".tick line").attr("stroke", "#1e293b"))

    g.append("g")
      .call(d3.axisLeft(y).ticks(5))
      .call((g) => g.select(".domain").remove())
      .call((g) => g.selectAll(".tick text").attr("fill", "#475569").style("font-size", "10px"))
      .call((g) => g.selectAll(".tick line").attr("stroke", "#1e293b").attr("stroke-dasharray", "3,3"))

    const series = [
      { key: "mysql_count" as const, color: COLORS.mysql },
      { key: "redis_count" as const, color: COLORS.redis },
      { key: "es_count" as const, color: COLORS.es },
    ]

    series.forEach(({ key, color }) => {
      const area = d3
        .area<TrendPoint>()
        .x((d) => x(d.timestamp)!)
        .y0(height)
        .y1((d) => y(d[key]))
        .curve(d3.curveMonotoneX)

      g.append("path")
        .datum(data)
        .attr("fill", color)
        .attr("fill-opacity", 0.06)
        .attr("d", area)

      const line = d3
        .line<TrendPoint>()
        .x((d) => x(d.timestamp)!)
        .y((d) => y(d[key]))
        .curve(d3.curveMonotoneX)

      g.append("path")
        .datum(data)
        .attr("fill", "none")
        .attr("stroke", color)
        .attr("stroke-width", 2)
        .attr("d", line)
    })

    const tooltip = d3
      .select(containerRef.current!)
      .append("div")
      .attr("class", "absolute hidden bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 pointer-events-none shadow-xl z-10")

    const bisect = (mx: number) => {
      const xPos = mx - margin.left
      let minDist = Infinity
      let closest = data[0]
      for (const d of data) {
        const dist = Math.abs((x(d.timestamp) ?? 0) - xPos)
        if (dist < minDist) {
          minDist = dist
          closest = d
        }
      }
      return closest
    }

    svg.append("rect")
      .attr("width", containerWidth)
      .attr("height", 220)
      .attr("fill", "none")
      .attr("pointer-events", "all")
      .on("mousemove", (event) => {
        const [mx] = d3.pointer(event)
        const d = bisect(mx)
        tooltip
          .classed("hidden", false)
          .html(
            `<div class="font-medium mb-1">${new Date(d.timestamp).toLocaleTimeString()}</div>
            <div style="color:${COLORS.mysql}">MySQL: ${d.mysql_count}</div>
            <div style="color:${COLORS.redis}">Redis: ${d.redis_count}</div>
            <div style="color:${COLORS.es}">ES: ${d.es_count}</div>`
          )
          .style("left", `${mx + 12}px`)
          .style("top", "40px")
      })
      .on("mouseleave", () => tooltip.classed("hidden", true))

    return () => {
      tooltip.remove()
    }
  }, [data])

  return (
    <div className="rounded-xl bg-slate-900/60 border border-slate-800/60 p-5 shadow-lg backdrop-blur-sm">
      <h3 className="text-sm font-medium text-slate-400 mb-4">慢查询趋势（24h）</h3>
      <div className="flex gap-4 mb-3">
        <span className="flex items-center gap-1.5 text-xs text-slate-500">
          <span className="w-2 h-2 rounded-full bg-blue-500" /> MySQL
        </span>
        <span className="flex items-center gap-1.5 text-xs text-slate-500">
          <span className="w-2 h-2 rounded-full bg-red-500" /> Redis
        </span>
        <span className="flex items-center gap-1.5 text-xs text-slate-500">
          <span className="w-2 h-2 rounded-full bg-amber-500" /> ES
        </span>
      </div>
      <div ref={containerRef} className="relative">
        <svg ref={ref} />
      </div>
    </div>
  )
}
