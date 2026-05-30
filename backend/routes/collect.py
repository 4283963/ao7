from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_session, async_session
from services.query_service import QueryService
from services.correlation_service import CorrelationService
from parsers.mysql_parser import MysqlParser
from parsers.redis_parser import RedisParser
from parsers.es_parser import ElasticsearchParser
from config import MYSQL_SLOW_LOG_PATH

router = APIRouter(prefix="/api", tags=["collect"])


@router.post("/collect/trigger")
async def trigger_collect():
    async with async_session() as session:
        mysql_count = 0
        try:
            with open(MYSQL_SLOW_LOG_PATH, "r") as f:
                text = f.read()
            parser = MysqlParser()
            records = parser.parse(text)
            if records:
                svc = QueryService(session)
                mysql_count = await svc.bulk_insert(records)
        except FileNotFoundError:
            pass

        redis_count = 0
        try:
            import redis as redis_lib
            r = redis_lib.Redis(host="localhost", port=6379, decode_responses=True)
            slowlog = r.slowlog_get(128)
            parser = RedisParser()
            records = parser.parse(slowlog)
            if records:
                svc = QueryService(session)
                redis_count = await svc.bulk_insert(records)
        except Exception:
            pass

        es_count = 0
        try:
            from elasticsearch import Elasticsearch as EsClient
            es = EsClient(["http://localhost:9200"])
            result = es.search(index="_all", body={"query": {"match_all": {}}}, size=100)
            records_raw = result.get("hits", {}).get("hits", [])
            parser = ElasticsearchParser()
            records = parser.parse(records_raw)
            if records:
                svc = QueryService(session)
                es_count = await svc.bulk_insert(records)
        except Exception:
            pass

        corr_svc = CorrelationService(session)
        corr_count = await corr_svc.run_correlation()

        return {
            "status": "ok",
            "collected": {
                "mysql": mysql_count,
                "redis": redis_count,
                "elasticsearch": es_count,
            },
            "correlations_found": corr_count,
        }
