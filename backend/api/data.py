from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from backend.core.db import get_db
from backend.models.database import NoteRecord, AdPlan

notes_router = APIRouter(prefix="/notes", tags=["notes"])
plans_router = APIRouter(prefix="/plans", tags=["plans"])


@notes_router.get("/{account_id}")
async def get_notes(account_id: str, limit: int = 50,
                    db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(NoteRecord)
        .where(NoteRecord.account_id == account_id)
        .order_by(desc(NoteRecord.scraped_at))
        .limit(limit)
    )
    notes = result.scalars().all()
    return [
        {
            "id": n.id,
            "note_id": n.note_id,
            "title": n.title,
            "cover_url": n.cover_url,
            "note_type": n.note_type,
            "likes": n.likes,
            "collects": n.collects,
            "comments": n.comments,
            "views": n.views,
            "ctr": n.ctr,
            "cpm": n.cpm,
            "leads": n.leads,
            "cost_per_lead": n.cost_per_lead,
            "spend": n.spend,
            "status": n.status,
            "scraped_at": n.scraped_at.isoformat(),
        }
        for n in notes
    ]


@plans_router.get("/{account_id}")
async def get_plans(account_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AdPlan)
        .where(AdPlan.account_id == account_id)
        .order_by(desc(AdPlan.scraped_at))
        .limit(50)
    )
    plans = result.scalars().all()
    return [
        {
            "id": p.id,
            "plan_id": p.plan_id,
            "plan_name": p.plan_name,
            "status": p.status,
            "budget": p.budget,
            "spend": p.spend,
            "target_audiences": p.target_audiences,
            "keywords": p.keywords,
            "bid_type": p.bid_type,
            "bid_price": p.bid_price,
            "leads": p.leads,
            "cost_per_lead": p.cost_per_lead,
            "roi": p.roi,
            "scraped_at": p.scraped_at.isoformat(),
        }
        for p in plans
    ]
