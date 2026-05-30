from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from models import SlowQuery
from typing import Optional, List, Dict, Any
from services.sanitizer import sanitize_query_text


class QueryService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_stats(self) -> Dict[str, Dict[str, float]]:
        result = {}
        for source in ["mysql", "redis", "elasticsearch"]:
            count_q = await self.session.execute(
                select(func.count(SlowQuery.id)).where(SlowQuery.source == source)
            )
            count = count_q.scalar() or 0

            avg_q = await self.session.execute(
                select(func.avg(SlowQuery.execution_time_ms)).where(SlowQuery.source == source)
            )
            avg_ms = float(avg_q.scalar() or 0)

            p99_q = await self.session.execute(
                select(SlowQuery.execution_time_ms)
                .where(SlowQuery.source == source)
                .order_by(desc(SlowQuery.execution_time_ms))
            )
            rows = p99_q.scalars().all()
            if rows:
                idx = max(0, int(len(rows) * 0.01) - 1)
                p99_ms = float(rows[idx])
            else:
                p99_ms = 0.0

            result[source] = {"count": count, "avg_ms": round(avg_ms, 2), "p99_ms": round(p99_ms, 2)}
        return result

    async def get_trend(self, hours: int = 24) -> List[Dict[str, Any]]:
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        points = []
        for i in range(hours):
            start = now - timedelta(hours=i + 1)
            end = now - timedelta(hours=i)
            point = {"timestamp": end.isoformat(), "mysql_count": 0, "redis_count": 0, "es_count": 0}
            for source, key in [("mysql", "mysql_count"), ("redis", "redis_count"), ("elasticsearch", "es_count")]:
                q = await self.session.execute(
                    select(func.count(SlowQuery.id)).where(
                        SlowQuery.source == source,
                        SlowQuery.timestamp >= start,
                        SlowQuery.timestamp < end,
                    )
                )
                point[key] = q.scalar() or 0
            points.append(point)
        points.reverse()
        return points

    async def list_queries(
        self, source: Optional[str] = None, page: int = 1, limit: int = 20
    ) -> Dict[str, Any]:
        q = select(SlowQuery)
        if source:
            q = q.where(SlowQuery.source == source)
        q = q.order_by(desc(SlowQuery.timestamp))

        total_q = await self.session.execute(
            select(func.count(SlowQuery.id)).select_from(q.subquery())
        )
        total = total_q.scalar() or 0

        q = q.offset((page - 1) * limit).limit(limit)
        result = await self.session.execute(q)
        items = result.scalars().all()

        return {
            "items": [self._to_dict(item) for item in items],
            "total": total,
        }

    async def get_query(self, query_id: str) -> Optional[Dict[str, Any]]:
        q = await self.session.execute(select(SlowQuery).where(SlowQuery.id == query_id))
        item = q.scalar_one_or_none()
        if not item:
            return None
        return self._to_dict(item)

    async def bulk_insert(self, records: List[Dict[str, Any]]) -> int:
        from datetime import datetime
        count = 0
        for r in records:
            ts = r.get("timestamp", "")
            if isinstance(ts, str) and ts:
                try:
                    parsed_ts = datetime.fromisoformat(ts)
                except ValueError:
                    parsed_ts = datetime.utcnow()
            else:
                parsed_ts = datetime.utcnow()

            obj = SlowQuery(
                source=r["source"],
                query_text=r["query_text"],
                execution_time_ms=r["execution_time_ms"],
                timestamp=parsed_ts,
                host=r.get("host", ""),
                database=r.get("database", ""),
                extra_json=r.get("extra_json", "{}"),
            )
            self.session.add(obj)
            count += 1
        await self.session.commit()
        return count

    def _to_dict(self, item: SlowQuery) -> Dict[str, Any]:
        import json
        extra = {}
        try:
            extra = json.loads(item.extra_json) if item.extra_json else {}
        except (json.JSONDecodeError, TypeError):
            pass
        return {
            "id": item.id,
            "source": item.source,
            "query_text": sanitize_query_text(item.source, item.query_text),
            "execution_time_ms": item.execution_time_ms,
            "timestamp": item.timestamp.isoformat() if item.timestamp else "",
            "host": item.host,
            "database": item.database,
            "extra": extra,
        }
