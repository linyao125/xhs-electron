"""
知识库 API
- 上传视频/PDF → 自动处理入库
- 查询知识库
- 查看学习笔记（AI分析时发现的盲点）
- 问答：结合知识库和你的账户数据回答问题
"""
import uuid
import os
import json
from datetime import datetime
from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update
from pydantic import BaseModel
from typing import Optional

from backend.core.db import get_db, AsyncSessionLocal
from backend.core.encryption import enc, dec, enc_json, dec_json
from backend.knowledge.models import KnowledgeDoc, KnowledgeChunk, LearningNote
from backend.knowledge.processor import (
    process_video, process_pdf, split_into_chunks, search_knowledge
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

UPLOAD_DIR = "/opt/xhs-ad-assistant/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── 文档上传 ──────────────────────────────────────────────────────────────────

@router.post("/upload")
async def upload_doc(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    category: str = Form("general"),
    db: AsyncSession = Depends(get_db),
):
    """上传视频或PDF，后台自动处理"""
    ext = os.path.splitext(file.filename or "")[-1].lower()
    if ext not in (".mp4", ".mov", ".avi", ".pdf", ".txt", ".md"):
        raise HTTPException(400, "仅支持 mp4/mov/avi/pdf/txt/md 格式")

    source_type = "video" if ext in (".mp4", ".mov", ".avi") else \
                  "pdf" if ext == ".pdf" else "text"

    # 保存文件
    file_id = str(uuid.uuid4())
    save_path = os.path.join(UPLOAD_DIR, f"{file_id}{ext}")
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    # 创建文档记录
    doc = KnowledgeDoc(
        id=file_id,
        title=enc(file.filename or "未命名"),
        source_type=source_type,
        source_file=save_path,
        category=category,
        status="pending",
    )
    db.add(doc)
    await db.flush()

    background_tasks.add_task(_process_doc, file_id, save_path, source_type, category)

    return {"doc_id": file_id, "status": "pending",
            "message": f"文件已接收，正在后台处理（{source_type}）"}


async def _process_doc(doc_id: str, file_path: str, source_type: str, category: str):
    """后台处理：提取文字 → 切片 → 加密存库"""
    async with AsyncSessionLocal() as db:
        try:
            # 更新状态
            await db.execute(
                update(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
                .values(status="processing")
            )
            await db.commit()

            # 提取文字
            if source_type == "video":
                text = await process_video(file_path, doc_id, category)
            elif source_type == "pdf":
                text = await process_pdf(file_path)
            else:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()

            # 切片
            chunks = split_into_chunks(text)

            # 存片段（内容加密）
            for chunk in chunks:
                kc = KnowledgeChunk(
                    doc_id=doc_id,
                    chunk_index=chunk["index"],
                    content=enc(chunk["content"]),
                    keywords=chunk["keywords"],  # 关键词明文存，用于检索
                    category=category,
                )
                db.add(kc)

            # 更新文档状态
            await db.execute(
                update(KnowledgeDoc).where(KnowledgeDoc.id == doc_id).values(
                    full_text=enc(text[:5000]),  # 只存前5000字的摘要
                    chunk_count=len(chunks),
                    status="done",
                    processed_at=datetime.utcnow(),
                )
            )
            await db.commit()

        except Exception as e:
            await db.execute(
                update(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
                .values(status="failed")
            )
            await db.commit()
            print(f"知识库处理失败 [{doc_id}]: {e}")


# ── 知识库查询 ────────────────────────────────────────────────────────────────

@router.get("/docs")
async def list_docs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(KnowledgeDoc).order_by(desc(KnowledgeDoc.created_at))
    )
    docs = result.scalars().all()
    return [
        {"id": d.id, "title": dec(d.title), "source_type": d.source_type,
         "category": d.category, "chunk_count": d.chunk_count,
         "status": d.status, "created_at": d.created_at.isoformat()}
        for d in docs
    ]


class QARequest(BaseModel):
    question: str
    category: Optional[str] = None  # 限定检索范围


@router.post("/ask")
async def ask_knowledge(req: QARequest, db: AsyncSession = Depends(get_db)):
    """
    知识库问答：检索相关片段 → 组装成上下文 → 返回给前端让AI回答
    实际AI调用在本地 Ollama 客户端完成
    """
    q = select(KnowledgeChunk)
    if req.category:
        q = q.where(KnowledgeChunk.category == req.category)
    result = await db.execute(q.limit(200))
    all_chunks = result.scalars().all()

    # 解密内容用于检索
    chunks_data = [
        {"id": c.id, "content": dec(c.content) or "",
         "keywords": c.keywords or [], "category": c.category}
        for c in all_chunks
    ]

    # 关键词检索
    relevant = search_knowledge(req.question, chunks_data, top_k=5)
    context = "\n\n---\n\n".join([c["content"] for c in relevant])

    prompt = f"""你是一名有5年经验的小红书投流优化师。
请基于以下知识库内容回答问题。如果知识库中没有相关内容，请用你的专业知识回答并注明。

## 知识库参考内容
{context if context else '（知识库暂无相关内容）'}

## 问题
{req.question}

请用中文回答，结合实际投流场景给出可操作的建议。"""

    # 创建一个 pending 的问答任务，等待本地AI处理
    from backend.models.database import AIAnalysis
    analysis = AIAnalysis(
        id=str(uuid.uuid4()),
        account_id="knowledge_qa",  # 特殊标记
        analysis_type="knowledge_qa",
        prompt_snapshot=prompt,
        status="pending",
    )
    db.add(analysis)
    await db.flush()

    return {
        "analysis_id": analysis.id,
        "status": "pending",
        "context_chunks": len(relevant),
        "message": "问题已提交，等待本地AI回答"
    }


# ── 学习笔记 ──────────────────────────────────────────────────────────────────

@router.get("/learning-notes")
async def list_learning_notes(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LearningNote).order_by(desc(LearningNote.created_at))
    )
    notes = result.scalars().all()
    return [
        {"id": n.id, "topic": dec(n.topic), "content": dec(n.content),
         "source": n.source, "is_mastered": n.is_mastered,
         "created_at": n.created_at.isoformat()}
        for n in notes
    ]


@router.post("/learning-notes/{note_id}/master")
async def mark_mastered(note_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LearningNote).where(LearningNote.id == note_id)
    )
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(404, "笔记不存在")
    note.is_mastered = min(2, note.is_mastered + 1)
    return {"ok": True, "is_mastered": note.is_mastered}


async def save_learning_note(db, topic: str, content: str,
                              source: str = "analysis", account_id: str = None):
    """由AI分析模块调用，记录发现的知识盲点"""
    note = LearningNote(
        topic=enc(topic),
        content=enc(content),
        source=source,
        related_account=account_id,
    )
    db.add(note)
