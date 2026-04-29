from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from backend.core.db import get_db
from backend.core.encryption import enc, dec
from backend.models.database import Account, NoteRecord, AdPlan, BalanceRecord
import uuid
from datetime import datetime

router = APIRouter(prefix="/scrape", tags=["scrape"])


class CookieUpdate(BaseModel):
    account_id: str
    cookie: str  # JSON格式的Cookie列表（Playwright格式）或普通Cookie字符串


class ScrapeRequest(BaseModel):
    account_id: str
    tasks: list = ["balance", "plans", "notes"]
    date: Optional[str] = None


@router.post("/cookie")
async def save_cookie(data: CookieUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).where(Account.id == data.account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "账户不存在")
    account.cookie_data = enc(data.cookie)
    await db.flush()
    return {"ok": True, "msg": "Cookie已保存"}


@router.post("/trigger")
async def trigger_scrape(data: ScrapeRequest, background_tasks: BackgroundTasks,
                          db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).where(Account.id == data.account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "账户不存在")

    # 获取账户信息用于登录
    username = account.username
    from backend.core.security import decrypt_password
    password = decrypt_password(account.password) if account.password else None
    cookie_json = dec(account.cookie_data) if account.cookie_data else None

    if not password and not cookie_json:
        raise HTTPException(400, "账户没有密码或Cookie，无法登录")

    background_tasks.add_task(
        run_scrape,
        data.account_id, username, password, cookie_json,
        data.tasks, data.date
    )
    return {"ok": True, "msg": "抓取任务已启动（约30-60秒）"}


async def run_scrape(account_id: str, username: str, password: str,
                     cookie_json: str, tasks: list, date: Optional[str]):
    from backend.core.db import AsyncSessionLocal
    from backend.crawler.juguang import JuguangCrawler

    async with AsyncSessionLocal() as db:
        try:
            async with JuguangCrawler(headless=False) as crawler:
                # 尝试Cookie登录，失败则密码登录
                logged_in = False
                if cookie_json:
                    logged_in = await crawler.restore_session(cookie_json)

                if not logged_in and password:
                    logged_in = await crawler.login_with_password(username, password)
                    if logged_in:
                        # 保存新Cookie
                        new_cookie = await crawler.get_cookies_json()
                        result = await db.execute(
                            select(Account).where(Account.id == account_id)
                        )
                        account = result.scalar_one_or_none()
                        if account:
                            account.cookie_data = enc(new_cookie)

                if not logged_in:
                    print(f"[scrape] 登录失败 account={account_id}")
                    return

                # 抓取数据
                data = await crawler.fetch_all(tasks=tasks)
                print(f"[scrape] 余额: {data['balance']}")
                print(f"[scrape] 计划: {len(data['plans'])} 个")
                print(f"[scrape] 笔记: {len(data['notes'])} 条")

                # 存余额
                balance = data.get("balance", {})
                if balance and balance.get("balance", 0) > 0:
                    db.add(BalanceRecord(
                        id=str(uuid.uuid4()),
                        account_id=account_id,
                        balance=balance["balance"],
                        daily_cost=balance.get("daily_cost"),
                        recorded_at=datetime.now(),
                    ))

                    # 检查余额告警
                    result = await db.execute(
                        select(Account).where(Account.id == account_id)
                    )
                    account = result.scalar_one_or_none()
                    if account and balance["balance"] < account.balance_threshold:
                        from backend.core.ws_manager import manager
                        await manager.broadcast({
                            "type": "alert",
                            "account_name": account.name,
                            "message": f"余额不足！当前¥{balance['balance']:.2f}，低于警戒线¥{account.balance_threshold}",
                            "balance": balance["balance"],
                            "threshold": account.balance_threshold,
                        })

                # 存计划
                for p in data.get("plans", []):
                    existing = await db.execute(
                        select(AdPlan).where(
                            AdPlan.account_id == account_id,
                            AdPlan.plan_id == p["plan_id"],
                        )
                    )
                    rec = existing.scalar_one_or_none()
                    if rec:
                        rec.plan_name = p.get("plan_name", "")
                        rec.status = p.get("status", "")
                        rec.spend = p.get("spend", 0)
                        rec.roi = p.get("roi", 0)
                        rec.leads = p.get("leads", 0)
                        rec.cost_per_lead = p.get("cost_per_lead", 0)
                        rec.clicks = p.get("click", 0)
                        rec.ctr = p.get("ctr", 0)
                        rec.revenue = p.get("revenue", 0)
                        rec.raw_data = p.get("raw_data")
                    else:
                        db.add(AdPlan(
                            id=str(uuid.uuid4()),
                            account_id=account_id,
                            plan_id=p.get("plan_id", ""),
                            plan_name=p.get("plan_name", ""),
                            status=p.get("status", ""),
                            spend=p.get("spend", 0),
                            roi=p.get("roi", 0),
                            leads=p.get("leads", 0),
                            cost_per_lead=p.get("cost_per_lead", 0),
                            clicks=p.get("click", 0),
                            ctr=p.get("ctr", 0),
                            revenue=p.get("revenue", 0),
                            raw_data=p.get("raw_data"),
                        ))

                # 存笔记
                for n in data.get("notes", []):
                    if not n.get("note_id"):
                        continue
                    existing = await db.execute(
                        select(NoteRecord).where(
                            NoteRecord.account_id == account_id,
                            NoteRecord.note_id == n["note_id"],
                        )
                    )
                    rec = existing.scalar_one_or_none()
                    if rec:
                        rec.title = n.get("title", "")
                        rec.spend = n.get("spend", 0)
                        rec.ctr = n.get("ctr", 0)
                        rec.cpm = n.get("cpm", 0)
                        rec.roi = n.get("roi", 0)
                        rec.leads = n.get("leads", 0)
                        rec.cost_per_lead = n.get("cost_per_lead", 0)
                        rec.orders = n.get("goods_order", 0)
                        rec.revenue = n.get("revenue", 0)
                        rec.raw_data = n.get("raw_data")
                    else:
                        db.add(NoteRecord(
                            id=str(uuid.uuid4()),
                            account_id=account_id,
                            note_id=n.get("note_id", ""),
                            title=n.get("title", ""),
                            spend=n.get("spend", 0),
                            ctr=n.get("ctr", 0),
                            cpm=n.get("cpm", 0),
                            roi=n.get("roi", 0),
                            leads=n.get("leads", 0),
                            cost_per_lead=n.get("cost_per_lead", 0),
                            orders=n.get("goods_order", 0),
                            revenue=n.get("revenue", 0),
                            raw_data=n.get("raw_data"),
                        ))

                await db.commit()
                print(f"[scrape] 账户 {account_id} 完成")

        except Exception as e:
            await db.rollback()
            print(f"[scrape] 失败: {e}")
            import traceback
            traceback.print_exc()
