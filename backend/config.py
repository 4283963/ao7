import os

DB_PATH = os.getenv("SLOW_QUERY_DB_PATH", "slow_query.db")
MYSQL_SLOW_LOG_PATH = os.getenv("MYSQL_SLOW_LOG_PATH", "/var/log/mysql/slow.log")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
COLLECT_INTERVAL_SECONDS = int(os.getenv("COLLECT_INTERVAL_SECONDS", "60"))
CORRELATION_TIME_WINDOW_SECONDS = int(os.getenv("CORRELATION_TIME_WINDOW_SECONDS", "5"))
