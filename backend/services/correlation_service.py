import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models import SlowQuery, CorrelationGroup, CorrelationMember
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config import CORRELATION_TIME_WINDOW_SECONDS


class CorrelationService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def run_correlation(self) -> int:
        cutoff = datetime.utcnow() - timedelta(hours=1)
        q = await self.session.execute(
            select(SlowQuery).where(SlowQuery.timestamp >= cutoff).order_by(SlowQuery.timestamp)
        )
        queries = q.scalars().all()

        if not queries:
            return 0

        groups = self._find_correlations(queries)
        count = 0
        for group in groups:
            group_id = str(uuid.uuid4())
            bottleneck = max(group, key=lambda x: x.execution_time_ms)
            total_time = sum(q.execution_time_ms for q in group)

            reasons = []
            if len(set(q.source for q in group)) > 1:
                reasons.append("跨数据源关联")
            if len(set(q.host for q in group)) > 1:
                reasons.append("跨主机关联")

            cg = CorrelationGroup(
                id=group_id,
                bottleneck_query_id=bottleneck.id,
                total_time_ms=total_time,
                correlation_reason="; ".join(reasons) if reasons else "时间窗口关联",
            )
            self.session.add(cg)

            for seq, query in enumerate(group):
                cm = CorrelationMember(
                    id=str(uuid.uuid4()),
                    group_id=group_id,
                    query_id=query.id,
                    sequence=seq,
                )
                self.session.add(cm)
            count += 1

        await self.session.commit()
        return count

    def _find_correlations(self, queries: List[SlowQuery]) -> List[List[SlowQuery]]:
        groups = []
        used = set()
        window = timedelta(seconds=CORRELATION_TIME_WINDOW_SECONDS)

        for i, q in enumerate(queries):
            if i in used:
                continue
            group = [q]
            used.add(i)
            for j in range(i + 1, len(queries)):
                if j in used:
                    continue
                if abs((queries[j].timestamp - q.timestamp).total_seconds()) <= window.total_seconds():
                    group.append(queries[j])
                    used.add(j)
            if len(group) >= 2:
                groups.append(group)

        return groups

    async def list_correlations(self, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        total_q = await self.session.execute(select(CorrelationGroup))
        all_groups = total_q.scalars().all()
        total = len(all_groups)

        offset = (page - 1) * limit
        page_groups = all_groups[offset: offset + limit]

        items = []
        for cg in page_groups:
            members_q = await self.session.execute(
                select(CorrelationMember).where(CorrelationMember.group_id == cg.id).order_by(CorrelationMember.sequence)
            )
            members = members_q.scalars().all()

            queries = []
            for m in members:
                sq = await self.session.execute(select(SlowQuery).where(SlowQuery.id == m.query_id))
                query = sq.scalar_one_or_none()
                if query:
                    queries.append(self._query_to_dict(query))

            items.append({
                "id": cg.id,
                "queries": queries,
                "bottleneck_query_id": cg.bottleneck_query_id,
                "total_time_ms": cg.total_time_ms,
                "correlation_reason": cg.correlation_reason,
            })

        return {"items": items, "total": total}

    def _query_to_dict(self, item: SlowQuery) -> Dict[str, Any]:
        import json
        extra = {}
        try:
            extra = json.loads(item.extra_json) if item.extra_json else {}
        except (json.JSONDecodeError, TypeError):
            pass
        return {
            "id": item.id,
            "source": item.source,
            "query_text": item.query_text,
            "execution_time_ms": item.execution_time_ms,
            "timestamp": item.timestamp.isoformat() if item.timestamp else "",
            "host": item.host,
            "database": item.database,
            "extra": extra,
        }
