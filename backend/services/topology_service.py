import uuid
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models import SlowQuery, CorrelationGroup, CorrelationMember
from typing import Dict, Any, List


class TopologyService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_topology(self) -> Dict[str, Any]:
        q = await self.session.execute(select(SlowQuery))
        all_queries = q.scalars().all()

        if not all_queries:
            return {"nodes": [], "edges": [], "bottleneck_path": []}

        nodes = self._build_nodes(all_queries)
        edges = self._build_edges(all_queries)
        bottleneck_path = self._compute_bottleneck_path(nodes, edges)

        return {
            "nodes": nodes,
            "edges": edges,
            "bottleneck_path": bottleneck_path,
        }

    def _build_nodes(self, queries: List[SlowQuery]) -> List[Dict[str, Any]]:
        node_map: Dict[str, Dict[str, Any]] = {}

        app_queries = {}
        for q in queries:
            app_key = f"app-{q.host}"
            if app_key not in app_queries:
                app_queries[app_key] = []
            app_queries[app_key].append(q)

        for app_key, qs in app_queries.items():
            host = qs[0].host if qs else ""
            node_id = f"app-{host}"
            if node_id not in node_map:
                node_map[node_id] = {
                    "id": node_id,
                    "type": "app",
                    "label": f"App [{host}]" if host else "App [unknown]",
                    "slow_query_count": len(qs),
                    "avg_time_ms": round(sum(q.execution_time_ms for q in qs) / len(qs), 2),
                    "max_time_ms": round(max(q.execution_time_ms for q in qs), 2),
                }

        for q in queries:
            node_id = f"{q.source}-{q.host}"
            if node_id not in node_map:
                same_source = [x for x in queries if x.source == q.source and x.host == q.host]
                node_map[node_id] = {
                    "id": node_id,
                    "type": q.source,
                    "label": f"{q.source.upper()} [{q.host}]" if q.host else f"{q.source.upper()} [default]",
                    "slow_query_count": len(same_source),
                    "avg_time_ms": round(sum(x.execution_time_ms for x in same_source) / len(same_source), 2),
                    "max_time_ms": round(max(x.execution_time_ms for x in same_source), 2),
                }

        return list(node_map.values())

    def _build_edges(self, queries: List[SlowQuery]) -> List[Dict[str, Any]]:
        from collections import defaultdict
        edge_map: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"weight": 0, "max_time_ms": 0.0, "source_app": "", "target_db": ""})

        for q in queries:
            source_app = f"app-{q.host}"
            target_db = f"{q.source}-{q.host}"
            edge_key = f"{source_app}->{target_db}"
            edge_map[edge_key]["weight"] += 1
            edge_map[edge_key]["max_time_ms"] = max(edge_map[edge_key]["max_time_ms"], q.execution_time_ms)
            edge_map[edge_key]["source_app"] = source_app
            edge_map[edge_key]["target_db"] = target_db

        edges = []
        for key, val in edge_map.items():
            edges.append({
                "source": val["source_app"],
                "target": val["target_db"],
                "weight": val["weight"],
                "max_time_ms": round(val["max_time_ms"], 2),
                "is_bottleneck": False,
            })

        return edges

    def _compute_bottleneck_path(self, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> List[str]:
        if not edges:
            return []

        max_edge = max(edges, key=lambda e: e["max_time_ms"])
        max_edge["is_bottleneck"] = True

        bottleneck_target = max_edge["target"]
        target_node = next((n for n in nodes if n["id"] == bottleneck_target), None)

        if not target_node:
            return [max_edge["source"], max_edge["target"]]

        max_node = max(nodes, key=lambda n: n["max_time_ms"])

        path = [max_edge["source"]]
        if max_edge["target"] != max_node["id"]:
            path.append(max_edge["target"])
            path.append(max_node["id"])
        else:
            path.append(max_edge["target"])

        return path
