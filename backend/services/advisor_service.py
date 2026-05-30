import re
import json
from collections import defaultdict
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from models import SlowQuery
from typing import List, Dict, Any


class AdvisorService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_recommendations(self, limit: int = 10) -> List[Dict[str, Any]]:
        all_queries_q = await self.session.execute(
            select(SlowQuery).order_by(desc(SlowQuery.timestamp)).limit(1000)
        )
        all_queries = all_queries_q.scalars().all()

        if not all_queries:
            return []

        recommendations: List[Dict[str, Any]] = []

        mysql_recs = self._analyze_mysql(
            [q for q in all_queries if q.source == "mysql"]
        )
        recommendations.extend(mysql_recs)

        redis_recs = self._analyze_redis(
            [q for q in all_queries if q.source == "redis"]
        )
        recommendations.extend(redis_recs)

        es_recs = self._analyze_elasticsearch(
            [q for q in all_queries if q.source == "elasticsearch"]
        )
        recommendations.extend(es_recs)

        recommendations.sort(key=lambda x: x["severity_score"], reverse=True)
        return recommendations[:limit]

    def _analyze_mysql(self, queries: List[SlowQuery]) -> List[Dict[str, Any]]:
        if not queries:
            return []

        recs = []
        pattern_map = defaultdict(list)

        for q in queries:
            pattern = self._normalize_sql_pattern(q.query_text)
            pattern_map[pattern].append(q)

        for pattern, p_queries in pattern_map.items():
            count = len(p_queries)
            avg_time = sum(q.execution_time_ms for q in p_queries) / count
            max_time = max(q.execution_time_ms for q in p_queries)

            if count < 3 and avg_time < 2000:
                continue

            severity = self._calc_severity(avg_time, count)

            where_fields = self._extract_where_fields(pattern)
            join_fields = self._extract_join_fields(pattern)
            order_by_fields = self._extract_order_by_fields(pattern)
            group_by_fields = self._extract_group_by_fields(pattern)

            high_scan_ratio = False
            for q in p_queries:
                try:
                    extra = json.loads(q.extra_json) if q.extra_json else {}
                    rows_examined = extra.get("rows_examined", 0)
                    rows_sent = extra.get("rows_sent", 0)
                    if rows_examined > 0 and rows_sent > 0 and rows_examined / max(rows_sent, 1) > 100:
                        high_scan_ratio = True
                        break
                except (json.JSONDecodeError, TypeError):
                    pass

            suggestions = []

            if high_scan_ratio or avg_time > 3000:
                if where_fields:
                    field = where_fields[0]
                    suggestions.append(
                        f"建议对 `{field}` 字段添加索引，减少全表扫描"
                    )
                if join_fields:
                    field = join_fields[0]
                    suggestions.append(
                        f"建议对 JOIN 字段 `{field}` 添加索引，加速关联查询"
                    )
                if order_by_fields:
                    field = order_by_fields[0]
                    suggestions.append(
                        f"建议对 ORDER BY 字段 `{field}` 添加索引，避免文件排序"
                    )
                if group_by_fields:
                    field = group_by_fields[0]
                    suggestions.append(
                        f"建议对 GROUP BY 字段 `{field}` 添加索引，优化分组性能"
                    )

            if "SELECT *" in pattern.upper():
                suggestions.append("建议避免使用 SELECT *，只查询需要的字段")

            if re.search(r"LIKE\s+['\"]%", pattern, re.IGNORECASE):
                suggestions.append("LIKE 前置 % 无法使用索引，建议改用全文检索或调整查询方式")

            if not suggestions:
                if avg_time > 5000:
                    suggestions.append("查询耗时较长，建议分析执行计划，考虑添加合适的索引")
                elif count >= 5:
                    suggestions.append("该模式查询较频繁，建议评估是否可以增加缓存层")

            if suggestions:
                sample = p_queries[0]
                recs.append({
                    "id": f"mysql-{len(recs)}",
                    "type": "mysql",
                    "category": "索引优化" if high_scan_ratio else "查询优化",
                    "title": f"MySQL 慢查询模式（{count}次）",
                    "severity": "high" if severity > 70 else ("medium" if severity > 40 else "low"),
                    "severity_score": severity,
                    "suggestions": suggestions,
                    "pattern": pattern,
                    "stats": {
                        "count": count,
                        "avg_time_ms": round(avg_time, 2),
                        "max_time_ms": round(max_time, 2),
                        "sample_query_id": sample.id,
                    },
                })

        return recs

    def _analyze_redis(self, queries: List[SlowQuery]) -> List[Dict[str, Any]]:
        if not queries:
            return []

        recs = []
        cmd_map = defaultdict(list)

        for q in queries:
            parts = q.query_text.split()
            cmd = parts[0].upper() if parts else "UNKNOWN"
            cmd_map[cmd].append(q)

        slow_count = len([q for q in queries if q.execution_time_ms > 1000])
        if slow_count >= 5:
            avg_slow = sum(q.execution_time_ms for q in queries if q.execution_time_ms > 1000) / slow_count
            severity = min(100, slow_count * 10 + avg_slow / 50)

            recs.append({
                "id": "redis-capacity",
                "type": "redis",
                "category": "容量规划",
                "title": "Redis 高频慢查询告警",
                "severity": "high" if severity > 70 else "medium",
                "severity_score": severity,
                "suggestions": [
                    "Redis 实例出现大量慢查询，建议检查内存使用情况，考虑扩容或分片",
                    "建议排查 bigkey，大 key 的读写会阻塞整个实例",
                    "建议开启 Redis 慢日志持久化，持续监控",
                ],
                "pattern": "redis-high-latency",
                "stats": {
                    "slow_query_count": slow_count,
                    "avg_slow_time_ms": round(avg_slow, 2),
                    "total_count": len(queries),
                },
            })

        for cmd, qs in cmd_map.items():
            if len(qs) >= 10 and cmd in ["KEYS", "SMEMBERS", "LRANGE", "HGETALL", "ZRANGE"]:
                avg = sum(q.execution_time_ms for q in qs) / len(qs)
                severity = min(100, len(qs) * 5 + avg / 30)

                cmd_suggestions = {
                    "KEYS": "KEYS 命令会阻塞 Redis，生产环境禁止使用，建议改用 SCAN",
                    "LRANGE": "频繁大范围 LRANGE 操作，建议考虑分页或缩短列表长度",
                    "HGETALL": "大 Hash 的 HGETALL 很慢，建议按需获取字段或拆分",
                    "SMEMBERS": "大 Set 的 SMEMBERS 建议用 SSCAN 分批获取",
                    "ZRANGE": "大范围 ZRANGE 操作考虑限制返回数量",
                }

                suggestions = [cmd_suggestions.get(cmd, f"高频 {cmd} 命令，建议评估是否有更优实现")]

                recs.append({
                    "id": f"redis-cmd-{cmd.lower()}",
                    "type": "redis",
                    "category": "命令优化",
                    "title": f"高频慢命令 {cmd}（{len(qs)}次）",
                    "severity": "medium" if severity > 40 else "low",
                    "severity_score": severity,
                    "suggestions": suggestions,
                    "pattern": f"{cmd} pattern",
                    "stats": {
                        "command": cmd,
                        "count": len(qs),
                        "avg_time_ms": round(avg, 2),
                        "sample_query_id": qs[0].id,
                    },
                })

        return recs

    def _analyze_elasticsearch(self, queries: List[SlowQuery]) -> List[Dict[str, Any]]:
        if not queries:
            return []

        recs = []
        slow_es = [q for q in queries if q.execution_time_ms > 3000]

        if len(slow_es) >= 5:
            avg = sum(q.execution_time_ms for q in slow_es) / len(slow_es)
            severity = min(100, len(slow_es) * 8 + avg / 100)

            suggestions = [
                "Elasticsearch 查询耗时过高，建议检查分片数是否合理",
                "建议优化查询 DSL，避免深度分页和大范围范围查询",
                "大结果集查询建议使用 scroll 或 search_after",
            ]

            recs.append({
                "id": "es-performance",
                "type": "elasticsearch",
                "category": "性能优化",
                "title": "ES 查询性能告警",
                "severity": "high" if severity > 70 else "medium",
                "severity_score": severity,
                "suggestions": suggestions,
                "pattern": "es-slow-queries",
                "stats": {
                    "slow_query_count": len(slow_es),
                    "avg_time_ms": round(avg, 2),
                    "total_count": len(queries),
                },
            })

        index_map = defaultdict(list)
        for q in queries:
            if q.database:
                index_map[q.database].append(q)

        for idx, qs in index_map.items():
            slow = [q for q in qs if q.execution_time_ms > 2000]
            if len(slow) >= 3:
                avg = sum(q.execution_time_ms for q in slow) / len(slow)
                severity = min(100, len(slow) * 10 + avg / 80)

                recs.append({
                    "id": f"es-index-{idx}",
                    "type": "elasticsearch",
                    "category": "索引优化",
                    "title": f"索引 `{idx}` 慢查询集中",
                    "severity": "medium" if severity > 40 else "low",
                    "severity_score": severity,
                    "suggestions": [
                        f"索引 `{idx}` 慢查询较多，建议检查 mapping 设计，确认字段类型是否合理",
                        "建议评估分片数量，单个分片过大也会导致查询变慢",
                        "考虑增加索引刷新间隔，减少段合并开销",
                    ],
                    "pattern": f"index:{idx}",
                    "stats": {
                        "index": idx,
                        "slow_count": len(slow),
                        "avg_time_ms": round(avg, 2),
                        "sample_query_id": slow[0].id,
                    },
                })

        return recs

    def _normalize_sql_pattern(self, sql: str) -> str:
        pattern = re.sub(r"'[^']*'", "?", sql)
        pattern = re.sub(r'"[^"]*"', "?", pattern)
        pattern = re.sub(r"\b\d+\b", "?", pattern)
        pattern = re.sub(r"\s+", " ", pattern)
        return pattern.strip()

    def _extract_where_fields(self, sql: str) -> List[str]:
        fields = []
        where_match = re.search(r"WHERE\s+(.+?)(?:ORDER BY|GROUP BY|LIMIT|$)", sql, re.IGNORECASE | re.DOTALL)
        if where_match:
            clause = where_match.group(1)
            matches = re.findall(r"`?(\w+)`?\s*[=<>]", clause)
            for m in matches:
                if m.upper() not in ["AND", "OR", "NOT", "NULL", "?"] and m not in fields:
                    fields.append(m)
        return fields

    def _extract_join_fields(self, sql: str) -> List[str]:
        fields = []
        matches = re.findall(r"JOIN\s+.+?ON\s+`?(\w+)`?\s*=", sql, re.IGNORECASE)
        for m in matches:
            if m not in fields:
                fields.append(m)
        return fields

    def _extract_order_by_fields(self, sql: str) -> List[str]:
        fields = []
        match = re.search(r"ORDER BY\s+(.+?)(?:LIMIT|$)", sql, re.IGNORECASE | re.DOTALL)
        if match:
            clause = match.group(1)
            matches = re.findall(r"`?(\w+)`?", clause)
            for m in matches:
                if m.upper() not in ["ASC", "DESC"] and m not in fields:
                    fields.append(m)
        return fields

    def _extract_group_by_fields(self, sql: str) -> List[str]:
        fields = []
        match = re.search(r"GROUP BY\s+(.+?)(?:ORDER BY|HAVING|LIMIT|$)", sql, re.IGNORECASE | re.DOTALL)
        if match:
            clause = match.group(1)
            matches = re.findall(r"`?(\w+)`?", clause)
            for m in matches:
                if m.upper() not in ["AND", "OR", "ASC", "DESC"] and m not in fields:
                    fields.append(m)
        return fields

    def _calc_severity(self, avg_time: float, count: int) -> float:
        score = 0
        if avg_time > 10000:
            score += 50
        elif avg_time > 5000:
            score += 35
        elif avg_time > 2000:
            score += 20
        elif avg_time > 1000:
            score += 10

        if count >= 20:
            score += 50
        elif count >= 10:
            score += 35
        elif count >= 5:
            score += 20
        elif count >= 3:
            score += 10

        return min(100, score)
