"""
竞品抓取 API：触发关键词搜索、查看竞品数据
"""
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import List
import json

from backend.core.db import get_db, AsyncSessionLocal
from backend.core.security import decrypt_password
from backend.core.ws_manager import manager
from backend.models.database import Account, CompetitorNote
from backend.crawler.competitor import CompetitorCrawler
import uuid

router = APIRouter(prefix="/competitor", tags=["competitor"])

_running: dict[str, bool] = {}


class CompetitorScrapeRequest(BaseModel):
    account_id: str
    keywords: List[str]   # 可以覆盖账户设置的 competitor_keywords
    limit_per_keyword: int = 20


@router.post("/scrape")
async def scrape_competitor(req: CompetitorScrapeRequest,
                              background_tasks: BackgroundTasks,
                              db: AsyncSession = Depends(get_db)):
    if _running.get(req.account_id):
        raise HTTPException(409, "该账户正在抓取竞品，请稍候")

    result = await db.execute(select(Account).where(Account.id == req.account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "账户不存在")

    keywords = req.keywords or account.competitor_keywords or []
    if not keywords:
        raise HTTPException(400, "未设置竞品关键词，请先在账户配置中添加")

    _running[req.account_id] = True
    background_tasks.add_task(
        _scrape_task, req.account_id, account.name,
        keywords, req.limit_per_keyword, account.cookie_data
    )
    return {"ok": True, "keywords": keywords, "message": f"开始抓取 {len(keywords)} 个关键词的竞品数据"}


async def _scrape_task(account_id: str, account_name: str,
                        keywords: list, limit: int, cookie_data_str: str):
    try:
        cookie_data = json.loads(cookie_data_str) if cookie_data_str else None
        crawler = CompetitorCrawler(headless=True)

        for keyword in keywords:
            await manager.send_scrape_progress(
                account_id, account_name, "competitor",
                "running", f"正在搜索竞品：{keyword}"
            )
            try:
                notes = await crawler.search_notes(keyword, limit, cookie_data)
                async with AsyncSessionLocal() as db:
                    for n in notes:
                        record = CompetitorNote(
                            id=str(uuid.uuid4()),
                            account_id=account_id,
                            keyword=keyword,
                            note_id=n.get("note_id"),
                            title=n.get("title"),
                            cover_url=n.get("cover_url"),
                            note_type=n.get("note_type"),
                            author=n.get("author"),
                            likes=n.get("likes", 0),
                            collects=n.get("collects", 0),
                            comments=n.get("comments", 0),
                            tags=n.get("tags"),
                            rank_position=n.get("rank_position"),
                            is_promoted=n.get("is_promoted", False),
                            raw_data=n,
                        )
                        db.add(record)
                    await db.commit()
                await manager.send_scrape_progress(
                    account_id, account_name, "competitor",
                    "done", f"关键词「{keyword}」抓取完成，共{len(notes)}条"
                )
            except Exception as e:
                await manager.send_scrape_progress(
                    account_id, account_name, "competitor",
                    "error", f"关键词「{keyword}」抓取失败：{e}"
                )
    finally:
        _running[account_id] = False


@router.get("/notes/{account_id}")
async def get_competitor_notes(account_id: str, keyword: str = None,
                                limit: int = 50,
                                db: AsyncSession = Depends(get_db)):
    q = (select(CompetitorNote)
         .where(CompetitorNote.account_id == account_id)
         .order_by(desc(CompetitorNote.scraped_at))
         .limit(limit))
    if keyword:
        q = q.where(CompetitorNote.keyword == keyword)

    result = await db.execute(q)
    notes = result.scalars().all()
    return [
        {"id": n.id, "keyword": n.keyword, "title": n.title,
         "note_type": n.note_type, "author": n.author,
         "likes": n.likes, "collects": n.collects, "comments": n.comments,
         "rank_position": n.rank_position, "is_promoted": n.is_promoted,
         "cover_url": n.cover_url, "scraped_at": n.scraped_at.isoformat()}
        for n in notes
    ]
