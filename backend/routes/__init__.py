from routes.stats import router as stats_router
from routes.queries import router as queries_router
from routes.topology import router as topology_router
from routes.collect import router as collect_router
from routes.advisor import router as advisor_router

__all__ = ["stats_router", "queries_router", "topology_router", "collect_router", "advisor_router"]
