"""
截屏 API：手动截屏下载、历史截屏查询
自动截屏在 crawler/runner.py 的余额告警流程里触发
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from backend.core.db import get_db
from backend.models.database import Screenshot

router = APIRouter(prefix="/screenshots", tags=["screenshots"])


@router.get("/list/{account_id}")
async def list_screenshots(account_id: str, limit: int = 30,
                             db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Screenshot)
        .where(Screenshot.account_id == account_id)
        .order_by(desc(Screenshot.created_at))
        .limit(limit)
    )
    shots = result.scalars().all()
    return [
        {"id": s.id, "trigger": s.trigger, "file_name": s.file_name,
         "description": s.description, "created_at": s.created_at.isoformat()}
        for s in shots
    ]


@router.get("/download/{screenshot_id}")
async def download_screenshot(screenshot_id: str,
                               db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Screenshot).where(Screenshot.id == screenshot_id)
    )
    shot = result.scalar_one_or_none()
    if not shot:
        raise HTTPException(404, "截屏不存在")

    import os
    if not os.path.exists(shot.file_path):
        raise HTTPException(404, "截屏文件已不存在")

    return FileResponse(
        path=shot.file_path,
        filename=shot.file_name,
        media_type="image/png",
    )
