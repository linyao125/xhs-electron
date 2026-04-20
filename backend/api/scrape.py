from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import Optional, List
from backend.core.db import get_db
from backend.core.ws_manager import manager
from backend.models.database import Account, BalanceRecord, NoteRecord, AdPlan
from backend.crawler.runner import run_scrape_account
import asyncio

router = APIRouter(prefix="/scrape", tags=["scrape"])


class ScrapeRequest(BaseModel):
    account_id: str
    tasks: List[str] = ["balance", "notes", "plans"]
    # tasks 可选值: balance / notes / plans / competitor


class ScrapeStatus(BaseModel):
    account_id: str
    account_name: str
    status: str  # idle / running / done / error
    last_scraped_at: Optional[str] = None


# 简单的内存状态（单用户足够）
_running: dict[str, bool] = {}


@router.post("/start")
async def start_scrape(req: ScrapeRequest,
                        background_tasks: BackgroundTasks,
                        db: AsyncSession = Depends(get_db)):
    if _running.get(req.account_id):
        raise HTTPException(status_code=409, detail="该账户正在抓取中，请稍候")

    result = await db.execute(select(Account).where(Account.id == req.account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账户不存在")

    _running[req.account_id] = True
    background_tasks.add_task(
        _scrape_task, req.account_id, account.name, req.tasks
    )
    return {"ok": True, "message": f"开始抓取账户：{account.name}"}


async def _scrape_task(account_id: str, account_name: str, tasks: List[str]):
    try:
        await run_scrape_account(account_id, account_name, tasks)
    finally:
        _running[account_id] = False


@router.get("/status/{account_id}")
async def scrape_status(account_id: str):
    return {
        "account_id": account_id,
        "is_running": _running.get(account_id, False),
    }


@router.get("/balance-history/{account_id}")
async def balance_history(account_id: str, limit: int = 30,
                           db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(BalanceRecord)
        .where(BalanceRecord.account_id == account_id)
        .order_by(desc(BalanceRecord.recorded_at))
        .limit(limit)
    )
    records = result.scalars().all()
    return [
        {
            "balance": r.balance,
            "daily_cost": r.daily_cost,
            "recorded_at": r.recorded_at.isoformat(),
        }
        for r in reversed(records)
    ]
