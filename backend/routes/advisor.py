from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_session
from services.advisor_service import AdvisorService

router = APIRouter(prefix="/api", tags=["advisor"])


@router.get("/advisor/recommendations")
async def get_recommendations(limit: int = 10, session: AsyncSession = Depends(get_session)):
    svc = AdvisorService(session)
    return await svc.get_recommendations(limit)
