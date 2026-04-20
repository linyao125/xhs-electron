from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, Column, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from pydantic import BaseModel
from typing import Optional
from backend.core.db import get_db
from backend.core.encryption import enc, dec
from backend.models.database import Base
import uuid

router = APIRouter(prefix="/memory", tags=["memory"])


class AccountMemory(Base):
    __tablename__ = "account_memories"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    category = Column(String(50), default="general",
                      comment="strategy|pitfall|audience|note_insight|general")
    title = Column(String(300), comment="加密")
    content = Column(Text, comment="加密")
    tags = Column(String(500), comment="逗号分隔，明文，用于跨账户搜索")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class MemoryCreate(BaseModel):
    account_id: str
    category: str = "general"
    title: str
    content: str
    tags: Optional[str] = ""


class MemoryUpdate(BaseModel):
    category: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[str] = None


def _out(m):
    return {
        "id": m.id, "account_id": m.account_id, "category": m.category,
        "title": dec(m.title) or "", "content": dec(m.content) or "",
        "tags": m.tags or "",
        "created_at": m.created_at.isoformat() if m.created_at else "",
        "updated_at": m.updated_at.isoformat() if m.updated_at else "",
    }


@router.get("/{account_id}")
async def list_memories(account_id: str, category: str = None,
                        db: AsyncSession = Depends(get_db)):
    q = (select(AccountMemory)
         .where(AccountMemory.account_id == account_id)
         .order_by(desc(AccountMemory.updated_at)))
    if category:
        q = q.where(AccountMemory.category == category)
    result = await db.execute(q)
    return [_out(m) for m in result.scalars().all()]


@router.post("/")
async def create_memory(data: MemoryCreate, db: AsyncSession = Depends(get_db)):
    m = AccountMemory(
        id=str(uuid.uuid4()), account_id=data.account_id,
        category=data.category, title=enc(data.title),
        content=enc(data.content), tags=data.tags or "",
    )
    db.add(m)
    await db.flush()
    return _out(m)


@router.patch("/{memory_id}")
async def update_memory(memory_id: str, data: MemoryUpdate,
                        db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AccountMemory).where(AccountMemory.id == memory_id)
    )
    m = result.scalar_one_or_none()
    if not m:
        raise HTTPException(404, "记忆不存在")
    if data.title is not None: m.title = enc(data.title)
    if data.content is not None: m.content = enc(data.content)
    if data.category is not None: m.category = data.category
    if data.tags is not None: m.tags = data.tags
    await db.flush()
    return _out(m)


@router.delete("/{memory_id}")
async def delete_memory(memory_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AccountMemory).where(AccountMemory.id == memory_id)
    )
    m = result.scalar_one_or_none()
    if not m:
        raise HTTPException(404, "不存在")
    await db.delete(m)
    return {"ok": True}


@router.get("/search/global")
async def search_global(q: str, db: AsyncSession = Depends(get_db)):
    """跨账户搜索：只搜索明文tags字段"""
    if len(q) < 2:
        raise HTTPException(400, "搜索词太短")
    result = await db.execute(
        select(AccountMemory)
        .where(AccountMemory.tags.contains(q))
        .order_by(desc(AccountMemory.updated_at))
        .limit(20)
    )
    return [_out(m) for m in result.scalars().all()]
