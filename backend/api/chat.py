from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, Column, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from pydantic import BaseModel
from typing import Optional, List
from backend.core.db import get_db
from backend.models.database import Base
import uuid

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    role = Column(String(20), nullable=False, comment="user/assistant")
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class MessageCreate(BaseModel):
    account_id: str
    role: str
    content: str


@router.get("/history/{account_id}")
async def get_history(account_id: str, limit: int = 50,
                      db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.account_id == account_id)
        .order_by(ChatMessage.created_at)
        .limit(limit)
    )
    msgs = result.scalars().all()
    return [
        {"id": m.id, "role": m.role, "content": m.content,
         "time": m.created_at.strftime("%H:%M:%S")}
        for m in msgs
    ]


@router.post("/message")
async def save_message(data: MessageCreate, db: AsyncSession = Depends(get_db)):
    msg = ChatMessage(
        id=str(uuid.uuid4()),
        account_id=data.account_id,
        role=data.role,
        content=data.content,
    )
    db.add(msg)
    await db.flush()
    return {"ok": True, "id": msg.id}


@router.delete("/history/{account_id}")
async def clear_history(account_id: str, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import delete
    await db.execute(
        delete(ChatMessage).where(ChatMessage.account_id == account_id)
    )
    return {"ok": True}
