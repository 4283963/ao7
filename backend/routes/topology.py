from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_session
from services.topology_service import TopologyService
from services.correlation_service import CorrelationService

router = APIRouter(prefix="/api", tags=["topology"])


@router.get("/topology")
async def get_topology(session: AsyncSession = Depends(get_session)):
    svc = TopologyService(session)
    return await svc.get_topology()


@router.get("/correlations")
async def list_correlations(
    page: int = 1, limit: int = 20, session: AsyncSession = Depends(get_session)
):
    svc = CorrelationService(session)
    return await svc.list_correlations(page=page, limit=limit)
