import uuid
import random
from datetime import datetime, timedelta
from database import async_session
from models import SlowQuery, CorrelationGroup, CorrelationMember


MYSQL_QUERIES = [
    "SELECT * FROM orders WHERE user_id = ? AND status = 'pending'",
    "SELECT u.*, o.* FROM users u JOIN orders o ON u.id = o.user_id WHERE o.created_at > ?",
    "UPDATE inventory SET stock = stock - 1 WHERE product_id = ? AND stock > 0",
    "SELECT COUNT(*) FROM sessions WHERE last_active > ? GROUP BY user_id",
    "DELETE FROM audit_log WHERE created_at < DATE_SUB(NOW(), INTERVAL 90 DAY)",
    "SELECT p.*, c.name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.price > ?",
    "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
    "SELECT * FROM payments WHERE transaction_id LIKE ? AND amount > 1000",
]

REDIS_COMMANDS = [
    "GET user:session:abc123",
    "HGETALL cart:user:456",
    "ZRANGE leaderboard:daily 0 99 WITHSCORES",
    "SETNX lock:order:789 1 EX 30",
    "LRANGE notifications:user:123 0 49",
    "SMEMBERS permissions:role:admin",
    "INCR counter:api:rate:user:123",
    "MGET product:stock:1 product:stock:2 product:stock:3",
]

ES_QUERIES = [
    '{"query":{"bool":{"must":[{"match":{"message":"error"}},{"range":{"@timestamp":{"gte":"now-1h"}}}]}}}',
    '{"query":{"term":{"status":"500"}},"aggs":{"by_service":{"terms":{"field":"service.name"}}}}',
    '{"query":{"multi_match":{"query":"timeout","fields":["message","stacktrace"]}}}',
    '{"query":{"range":{"response_time":{"gte":5000}}},"sort":{"@timestamp":"desc"}}',
    '{"query":{"bool":{"filter":[{"term":{"level":"ERROR"}},{"range":{"@timestamp":{"gte":"now-5m"}}}]}}}',
    '{"query":{"wildcard":{"url.path":{"value":"/api/v2/*"}}}}',
    '{"query":{"exists":{"field":"exception.message"}},"size":200}',
    '{"query":{"match_phrase":{"service.name":"payment-gateway"}},"aggs":{"avg_time":{"avg":{"field":"duration"}}}}',
]

HOSTS = ["app-server-01", "app-server-02", "api-gateway-01"]
MYSQL_HOSTS = ["db-master-01", "db-replica-01", "db-replica-02"]
REDIS_HOSTS = ["redis-master-01", "redis-cache-01"]
ES_HOSTS = ["es-node-01", "es-node-02"]

MYSQL_DBS = ["orders_db", "users_db", "inventory_db"]
ES_INDICES = ["app-logs-2024.01", "service-metrics", "error-traces"]


async def seed_data():
    async with async_session() as session:
        count_q = await session.execute(
            __import__("sqlalchemy").select(__import__("sqlalchemy").func.count(SlowQuery.id))
        )
        existing = count_q.scalar() or 0
        if existing > 0:
            return

        now = datetime.utcnow()
        all_queries = []

        for i in range(60):
            host = random.choice(HOSTS)
            ts = now - timedelta(minutes=random.randint(0, 1440))
            q = SlowQuery(
                id=str(uuid.uuid4()),
                source="mysql",
                query_text=random.choice(MYSQL_QUERIES),
                execution_time_ms=round(random.uniform(100, 15000), 2),
                timestamp=ts,
                host=random.choice(MYSQL_HOSTS),
                database=random.choice(MYSQL_DBS),
                extra_json=str({
                    "lock_time_ms": round(random.uniform(0, 500), 2),
                    "rows_sent": random.randint(1, 10000),
                    "rows_examined": random.randint(1000, 500000),
                }),
            )
            session.add(q)
            all_queries.append(q)

        for i in range(40):
            host = random.choice(HOSTS)
            ts = now - timedelta(minutes=random.randint(0, 1440))
            q = SlowQuery(
                id=str(uuid.uuid4()),
                source="redis",
                query_text=random.choice(REDIS_COMMANDS),
                execution_time_ms=round(random.uniform(10, 5000), 2),
                timestamp=ts,
                host=random.choice(REDIS_HOSTS),
                database=str(random.randint(0, 15)),
                extra_json=str({
                    "client": f"10.0.{random.randint(1,10)}.{random.randint(1,255)}:{random.randint(30000,60000)}",
                }),
            )
            session.add(q)
            all_queries.append(q)

        for i in range(35):
            host = random.choice(HOSTS)
            ts = now - timedelta(minutes=random.randint(0, 1440))
            q = SlowQuery(
                id=str(uuid.uuid4()),
                source="elasticsearch",
                query_text=random.choice(ES_QUERIES),
                execution_time_ms=round(random.uniform(50, 8000), 2),
                timestamp=ts,
                host=random.choice(ES_HOSTS),
                database=random.choice(ES_INDICES),
                extra_json=str({
                    "search_type": random.choice(["query_then_fetch", "dfs_query_then_fetch"]),
                    "total_shards": random.randint(1, 20),
                }),
            )
            session.add(q)
            all_queries.append(q)

        await session.commit()

        all_queries.sort(key=lambda x: x.timestamp)
        groups = []
        used = set()
        for i, q in enumerate(all_queries):
            if i in used:
                continue
            group = [q]
            used.add(i)
            for j in range(i + 1, len(all_queries)):
                if j in used:
                    continue
                if abs((all_queries[j].timestamp - q.timestamp).total_seconds()) <= 5:
                    group.append(all_queries[j])
                    used.add(j)
            if len(group) >= 2:
                groups.append(group)

        for group in groups[:30]:
            bottleneck = max(group, key=lambda x: x.execution_time_ms)
            total_time = sum(q.execution_time_ms for q in group)
            reasons = []
            if len(set(q.source for q in group)) > 1:
                reasons.append("跨数据源关联")
            if len(set(q.host for q in group)) > 1:
                reasons.append("跨主机关联")

            cg = CorrelationGroup(
                id=str(uuid.uuid4()),
                bottleneck_query_id=bottleneck.id,
                total_time_ms=total_time,
                correlation_reason="; ".join(reasons) if reasons else "时间窗口关联",
            )
            session.add(cg)
            await session.flush()

            for seq, query in enumerate(group):
                cm = CorrelationMember(
                    id=str(uuid.uuid4()),
                    group_id=cg.id,
                    query_id=query.id,
                    sequence=seq,
                )
                session.add(cm)

        await session.commit()
        print("Seed data inserted successfully.")
