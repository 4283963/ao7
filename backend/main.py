from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from seed import seed_data
from routes.stats import router as stats_router
from routes.queries import router as queries_router
from routes.topology import router as topology_router
from routes.collect import router as collect_router
from routes.advisor import router as advisor_router
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed_data()
    start_scheduler()
    yield
    from scheduler import scheduler
    scheduler.shutdown()


app = FastAPI(title="Slow Query Analyzer", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stats_router)
app.include_router(queries_router)
app.include_router(topology_router)
app.include_router(collect_router)
app.include_router(advisor_router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
