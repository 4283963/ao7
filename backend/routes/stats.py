from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_session
from services.query_service import QueryService

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/stats")
async def get_stats(session: AsyncSession = Depends(get_session)):
    svc = QueryService(session)
    return await svc.get_stats()


@router.get("/trend")
async def get_trend(hours: int = 24, session: AsyncSession = Depends(get_session)):
    svc = QueryService(session)
    return await svc.get_trend(hours)
