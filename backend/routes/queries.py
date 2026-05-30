from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_session
from services.query_service import QueryService
from typing import Optional

router = APIRouter(prefix="/api", tags=["queries"])


@router.get("/queries")
async def list_queries(
    source: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
    session: AsyncSession = Depends(get_session),
):
    svc = QueryService(session)
    return await svc.list_queries(source=source, page=page, limit=limit)


@router.get("/queries/{query_id}")
async def get_query(query_id: str, session: AsyncSession = Depends(get_session)):
    svc = QueryService(session)
    result = await svc.get_query(query_id)
    if not result:
        raise HTTPException(status_code=404, detail="Query not found")
    return result
