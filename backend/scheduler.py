from apscheduler.schedulers.asyncio import AsyncIOScheduler
from config import COLLECT_INTERVAL_SECONDS
from routes.collect import trigger_collect

scheduler = AsyncIOScheduler()


def start_scheduler():
    scheduler.add_job(
        _run_collect,
        "interval",
        seconds=COLLECT_INTERVAL_SECONDS,
        id="slow_query_collect",
        replace_existing=True,
    )
    scheduler.start()


async def _run_collect():
    try:
        await trigger_collect()
    except Exception as e:
        print(f"Collect job error: {e}")
