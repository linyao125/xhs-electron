from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from backend.core.db import get_db
from backend.core.ws_manager import manager
from backend.models.database import AIAnalysis, Account, NoteRecord, AdPlan, CompetitorNote
from backend.ai.prompts import (
    build_ecommerce_note_vs_competitor,
    build_ecommerce_note_optimize,
    build_lead_note_optimize,
    build_lead_keyword_audience,
    build_lead_plan_optimize,
    build_seeding_bid_advice,
    build_seeding_campaign_review,
)
import uuid

router = APIRouter(prefix="/analysis", tags=["analysis"])


# 所有分析类型，按客户类型分组
ANALYSIS_TYPES = {
    "ecommerce": [
        {"key": "ecommerce_note_vs_competitor", "label": "笔记竞品对比",
         "desc": "对比竞品爆款笔记，拆解封面/标题/内容规律，给出下批笔记方向"},
        {"key": "ecommerce_note_optimize", "label": "笔记投放优化",
         "desc": "判断哪些笔记加量、哪些暂停，诊断消耗跑不起来的原因"},
    ],
    "lead": [
        {"key": "lead_note_optimize", "label": "笔记优化",
         "desc": "分析开口成本低的笔记特征，优化封面/内容引导私信"},
        {"key": "lead_keyword_audience", "label": "关键词与人群",
         "desc": "拆解目标人群搜索路径，补充高意向词，优化人群定向"},
        {"key": "lead_plan_optimize", "label": "计划结构优化",
         "desc": "固定预算内最大化精准开口数，给出预算分配和出价调整方案"},
    ],
    "seeding": [
        {"key": "seeding_bid_advice", "label": "出价调整方案",
         "desc": "分析当前CPM/CPC是否超标，给出具体调价方案（手动执行）"},
        {"key": "seeding_campaign_review", "label": "周期复盘",
         "desc": "总结什么笔记跑得好、为什么、如何复刻，下轮投放建议"},
    ],
}


class AnalysisRequest(BaseModel):
    account_id: str
    analysis_type: str
    target_id: Optional[str] = None


class AnalysisResultPush(BaseModel):
    analysis_id: str
    result: str
    model_used: str = "gemma4"


async def _build_prompt(analysis_type: str, account: Account,
                         target_id: Optional[str], db: AsyncSession) -> str:
    """根据分析类型和客户类型，调用对应的Prompt构建器"""

    # 拉取本账户数据
    notes_result = await db.execute(
        select(NoteRecord)
        .where(NoteRecord.account_id == account.id)
        .order_by(desc(NoteRecord.scraped_at))
        .limit(30)
    )
    notes = [_note_to_dict(n) for n in notes_result.scalars().all()]

    plans_result = await db.execute(
        select(AdPlan)
        .where(AdPlan.account_id == account.id)
        .order_by(desc(AdPlan.scraped_at))
        .limit(20)
    )
    plans = [_plan_to_dict(p) for p in plans_result.scalars().all()]

    # 拉取竞品数据（如果需要）
    competitor_notes = []
    if analysis_type in ("ecommerce_note_vs_competitor", "lead_note_optimize"):
        comp_result = await db.execute(
            select(CompetitorNote)
            .where(CompetitorNote.account_id == account.id)
            .order_by(desc(CompetitorNote.scraped_at))
            .limit(30)
        )
        competitor_notes = [_comp_to_dict(c) for c in comp_result.scalars().all()]

    # 按类型路由到对应 Prompt 构建器
    if analysis_type == "ecommerce_note_vs_competitor":
        return build_ecommerce_note_vs_competitor(account, notes, competitor_notes)
    elif analysis_type == "ecommerce_note_optimize":
        return build_ecommerce_note_optimize(account, notes)
    elif analysis_type == "lead_note_optimize":
        return build_lead_note_optimize(account, notes, competitor_notes)
    elif analysis_type == "lead_keyword_audience":
        return build_lead_keyword_audience(account, plans)
    elif analysis_type == "lead_plan_optimize":
        return build_lead_plan_optimize(account, plans)
    elif analysis_type == "seeding_bid_advice":
        return build_seeding_bid_advice(account, plans)
    elif analysis_type == "seeding_campaign_review":
        start = account.campaign_start.strftime("%Y-%m-%d") if account.campaign_start else "未设置"
        end = account.campaign_end.strftime("%Y-%m-%d") if account.campaign_end else "未设置"
        return build_seeding_campaign_review(account, notes, plans, start, end)
    else:
        raise HTTPException(400, f"未知分析类型: {analysis_type}")


@router.get("/types")
async def get_analysis_types():
    """返回所有分析类型（前端按客户类型过滤显示）"""
    return ANALYSIS_TYPES


@router.post("/request")
async def request_analysis(req: AnalysisRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).where(Account.id == req.account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "账户不存在")

    prompt = await _build_prompt(req.analysis_type, account, req.target_id, db)

    analysis = AIAnalysis(
        id=str(uuid.uuid4()),
        account_id=req.account_id,
        analysis_type=req.analysis_type,
        target_id=req.target_id,
        prompt_snapshot=prompt,
        status="pending",
    )
    db.add(analysis)
    await db.flush()

    return {"analysis_id": analysis.id, "status": "pending",
            "message": "分析任务已创建，等待本地AI处理"}


@router.get("/pending")
async def get_pending(db: AsyncSession = Depends(get_db)):
    """本地AI客户端轮询此接口拉取待处理任务"""
    result = await db.execute(
        select(AIAnalysis)
        .where(AIAnalysis.status == "pending")
        .order_by(AIAnalysis.created_at)
        .limit(5)
    )
    tasks = result.scalars().all()
    return [
        {"analysis_id": t.id, "analysis_type": t.analysis_type,
         "prompt": t.prompt_snapshot, "account_id": t.account_id}
        for t in tasks
    ]


@router.post("/submit")
async def submit_result(data: AnalysisResultPush, db: AsyncSession = Depends(get_db)):
    """本地AI分析完毕回传结果"""
    result = await db.execute(
        select(AIAnalysis).where(AIAnalysis.id == data.analysis_id)
    )
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(404, "分析任务不存在")

    analysis.result = data.result
    analysis.model_used = data.model_used
    analysis.status = "done"
    analysis.completed_at = datetime.utcnow()
    await db.flush()

    await manager.send_analysis_done(
        account_id=analysis.account_id,
        analysis_id=analysis.id,
        analysis_type=analysis.analysis_type,
    )
    return {"ok": True}


@router.get("/list/{account_id}")
async def list_analyses(account_id: str, limit: int = 30,
                         db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AIAnalysis)
        .where(AIAnalysis.account_id == account_id)
        .order_by(desc(AIAnalysis.created_at))
        .limit(limit)
    )
    return [
        {"id": a.id, "analysis_type": a.analysis_type, "status": a.status,
         "result": a.result, "created_at": a.created_at.isoformat(),
         "completed_at": a.completed_at.isoformat() if a.completed_at else None}
        for a in result.scalars().all()
    ]


# ── 工具函数 ──────────────────────────────────────────────────────────────────

def _note_to_dict(n: NoteRecord) -> dict:
    return {
        "note_id": n.note_id, "title": n.title, "note_type": n.note_type,
        "status": n.status, "spend": n.spend, "views": n.views,
        "clicks": n.clicks, "likes": n.likes, "collects": n.collects,
        "comments": n.comments, "interaction_count": n.interaction_count,
        "ctr": n.ctr, "cpm": n.cpm, "cpc": n.cpc,
        "interaction_cost": n.interaction_cost,
        "leads": n.leads, "cost_per_lead": n.cost_per_lead,
        "orders": n.orders, "revenue": n.revenue, "roi": n.roi,
    }


def _plan_to_dict(p: AdPlan) -> dict:
    return {
        "plan_id": p.plan_id, "plan_name": p.plan_name, "status": p.status,
        "budget": p.budget, "spend": p.spend,
        "keywords": p.keywords, "negative_keywords": p.negative_keywords,
        "target_audiences": p.target_audiences,
        "bid_type": p.bid_type, "bid_price": p.bid_price,
        "views": p.views, "clicks": p.clicks, "ctr": p.ctr,
        "cpm": p.cpm, "cpc": p.cpc,
        "interaction_count": p.interaction_count,
        "interaction_cost": p.interaction_cost,
        "leads": p.leads, "cost_per_lead": p.cost_per_lead,
        "roi": p.roi, "revenue": p.revenue,
    }


def _comp_to_dict(c: CompetitorNote) -> dict:
    return {
        "keyword": c.keyword, "note_id": c.note_id, "title": c.title,
        "note_type": c.note_type, "author": c.author,
        "likes": c.likes, "collects": c.collects, "comments": c.comments,
        "tags": c.tags, "description": c.description,
        "rank_position": c.rank_position, "is_promoted": c.is_promoted,
    }
