"""
抓取任务主入口
顺序执行：登录 → 余额（含自动截屏） → 笔记 → 计划
"""
import asyncio
import json
import uuid
from datetime import datetime

from backend.core.db import AsyncSessionLocal
from backend.core.security import decrypt_password
from backend.core.ws_manager import manager
from backend.models.database import Account, BalanceRecord, Alert, Screenshot
from backend.crawler.juguang import JuguangCrawler
from backend.crawler.screenshot import take_and_annotate
from sqlalchemy import select


async def run_scrape_account(account_id: str, account_name: str, tasks: list[str]):
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Account).where(Account.id == account_id))
        account = result.scalar_one_or_none()
        if not account:
            return

        password = decrypt_password(account.password)
        cookie_data = json.loads(account.cookie_data) if account.cookie_data else None

        await manager.send_scrape_progress(
            account_id, account_name, "login", "running", "正在登录..."
        )

        async with JuguangCrawler(headless=True) as crawler:
            logged_in = False
            if cookie_data:
                logged_in = await crawler.restore_session(cookie_data)

            if not logged_in:
                logged_in = await crawler.login(account.username, password)
                if logged_in:
                    cookies = await crawler.get_cookies()
                    account.cookie_data = json.dumps(cookies)
                    await db.commit()

            if not logged_in:
                await manager.send_scrape_progress(
                    account_id, account_name, "login", "error", "登录失败"
                )
                return

            await manager.send_scrape_progress(
                account_id, account_name, "login", "done", "登录成功"
            )

            # ── 余额抓取 + 自动截屏告警 ──────────────────────────────────────
            if "balance" in tasks:
                await manager.send_scrape_progress(
                    account_id, account_name, "balance", "running", "正在获取余额..."
                )
                try:
                    balance_info = await crawler.get_balance()
                    balance = balance_info["balance"]

                    record = BalanceRecord(
                        account_id=account_id,
                        balance=balance,
                        daily_cost=balance_info.get("daily_cost"),
                    )
                    db.add(record)

                    # 低于警戒线：自动截屏 + 弹窗告警
                    if balance < account.balance_threshold:
                        desc_text = (
                            f"余额¥{balance:.2f}，低于警戒线¥{account.balance_threshold:.2f}"
                        )

                        # 自动截屏
                        shot_info = await take_and_annotate(
                            page=crawler._page,
                            account_name=account_name,
                            description=desc_text,
                            trigger="balance_alert",
                        )

                        screenshot = Screenshot(
                            id=str(uuid.uuid4()),
                            account_id=account_id,
                            trigger="balance_alert",
                            file_path=shot_info["file_path"],
                            file_name=shot_info["file_name"],
                            page_url=crawler._page.url,
                            description=desc_text,
                        )
                        db.add(screenshot)
                        await db.flush()  # 获取screenshot.id

                        alert = Alert(
                            account_id=account_id,
                            alert_type="low_balance",
                            message=f"【{account_name}】{desc_text}",
                            current_value=balance,
                            threshold_value=account.balance_threshold,
                            screenshot_id=screenshot.id,
                        )
                        db.add(alert)

                        # WebSocket 推送（含截屏下载链接）
                        await manager.send_alert(
                            account_name=account_name,
                            account_id=account_id,
                            alert_type="low_balance",
                            message=f"【{account_name}】{desc_text}",
                            current_value=balance,
                            threshold_value=account.balance_threshold,
                            screenshot_id=screenshot.id,
                        )

                    await db.commit()
                    await manager.send_scrape_progress(
                        account_id, account_name, "balance", "done",
                        f"余额：¥{balance:.2f}"
                    )
                except Exception as e:
                    await manager.send_scrape_progress(
                        account_id, account_name, "balance", "error", str(e)
                    )

            # ── 笔记数据 ───────────────────────────────────────────────────────
            if "notes" in tasks:
                await manager.send_scrape_progress(
                    account_id, account_name, "notes", "running", "正在抓取笔记数据..."
                )
                try:
                    notes = await crawler.get_notes()
                    from backend.models.database import NoteRecord
                    for n in notes:
                        note = NoteRecord(
                            account_id=account_id,
                            note_id=n.get("note_id"),
                            title=n.get("title"),
                            cover_url=n.get("cover_url"),
                            note_type=n.get("note_type"),
                            likes=n.get("likes", 0),
                            collects=n.get("collects", 0),
                            comments=n.get("comments", 0),
                            views=n.get("views", 0),
                            clicks=n.get("clicks", 0),
                            interaction_count=n.get("interaction_count", 0),
                            ctr=n.get("ctr"),
                            cpm=n.get("cpm"),
                            cpc=n.get("cpc"),
                            interaction_cost=n.get("interaction_cost"),
                            leads=n.get("leads", 0),
                            cost_per_lead=n.get("cost_per_lead"),
                            orders=n.get("orders", 0),
                            revenue=n.get("revenue", 0),
                            roi=n.get("roi"),
                            spend=n.get("spend", 0),
                            status=n.get("status"),
                            raw_data=n,
                        )
                        db.add(note)
                    await db.commit()
                    await manager.send_scrape_progress(
                        account_id, account_name, "notes", "done",
                        f"已抓取 {len(notes)} 条笔记"
                    )
                except Exception as e:
                    await manager.send_scrape_progress(
                        account_id, account_name, "notes", "error", str(e)
                    )

            # ── 计划数据 ───────────────────────────────────────────────────────
            if "plans" in tasks:
                await manager.send_scrape_progress(
                    account_id, account_name, "plans", "running", "正在抓取计划数据..."
                )
                try:
                    plans = await crawler.get_plans()
                    from backend.models.database import AdPlan
                    for p in plans:
                        plan = AdPlan(
                            account_id=account_id,
                            plan_id=p.get("plan_id"),
                            plan_name=p.get("plan_name"),
                            status=p.get("status"),
                            budget=p.get("budget"),
                            spend=p.get("spend", 0),
                            target_audiences=p.get("target_audiences"),
                            keywords=p.get("keywords"),
                            negative_keywords=p.get("negative_keywords"),
                            bid_type=p.get("bid_type"),
                            bid_price=p.get("bid_price"),
                            views=p.get("views", 0),
                            clicks=p.get("clicks", 0),
                            ctr=p.get("ctr"),
                            cpm=p.get("cpm"),
                            cpc=p.get("cpc"),
                            interaction_count=p.get("interaction_count", 0),
                            interaction_cost=p.get("interaction_cost"),
                            roi=p.get("roi"),
                            revenue=p.get("revenue"),
                            leads=p.get("leads", 0),
                            cost_per_lead=p.get("cost_per_lead"),
                            raw_data=p,
                        )
                        db.add(plan)
                    await db.commit()
                    await manager.send_scrape_progress(
                        account_id, account_name, "plans", "done",
                        f"已抓取 {len(plans)} 个计划"
                    )
                except Exception as e:
                    await manager.send_scrape_progress(
                        account_id, account_name, "plans", "error", str(e)
                    )

        await manager.send_scrape_progress(
            account_id, account_name, "all", "done", "全部任务完成"
        )
