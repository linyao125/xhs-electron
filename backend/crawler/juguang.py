"""
聚光平台爬虫 - Playwright响应拦截版
不伪造请求，只监听浏览器真实API响应
"""
import asyncio
import json
from datetime import datetime
from typing import Optional
from playwright.async_api import async_playwright, Page, BrowserContext


class JuguangCrawler:
    BASE = "https://ad.xiaohongshu.com"
    LOGIN_URL = "https://ad.xiaohongshu.com"

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._pw = None
        self._browser = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._captured = {}

    async def __aenter__(self):
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(
            headless=self.headless,
            args=["--no-sandbox", "--disable-setuid-sandbox",
                  "--disable-blink-features=AutomationControlled"],
        )
        self._context = await self._browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
            locale="zh-CN",
        )
        self._page = await self._context.new_page()
        self._setup_intercept()
        return self

    async def __aexit__(self, *_):
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()

    def _setup_intercept(self):
        async def on_response(response):
            url = response.url
            try:
                if "account/balance" in url:
                    data = await response.json()
                    if data.get("success"):
                        d = data.get("data", {})
                        self._captured["balance"] = {
                            "balance": d.get("availableBalance", 0) / 100,
                            "daily_budget": d.get("accountBudget", 0) / 100,
                            "daily_cost": d.get("dayToSpending", 0) / 100,
                        }
                elif "rtb/campaign/list" in url:
                    data = await response.json()
                    if data.get("success"):
                        items = data.get("data", {}).get("list", [])
                        if items:
                            print(f"[intercept] 计划list长度: {len(items)}")
                            print(f"[intercept] 计划原始第一条: {items[0]}")
                            existing = self._captured.get("plans", [])
                            ids = {p["plan_id"] for p in existing}
                            for item in items:
                                parsed = self._parse_plan(item)
                                if parsed["plan_id"] not in ids:
                                    existing.append(parsed)
                                    ids.add(parsed["plan_id"])
                            self._captured["plans"] = existing
                elif "rtb/creative/list" in url:
                    data = await response.json()
                    if data.get("success"):
                        items = data.get("data", {}).get("list", [])
                        if items:
                            existing = self._captured.get("notes", [])
                            ids = {n["note_id"] for n in existing}
                            for item in items:
                                parsed = self._parse_creative(item)
                                if parsed["note_id"] not in ids:
                                    existing.append(parsed)
                                    ids.add(parsed["note_id"])
                            self._captured["notes"] = existing
            except Exception:
                pass

        self._page.on("response", on_response)

    async def restore_session(self, cookie_data: str) -> bool:
        try:
            if cookie_data.strip().startswith("["):
                cookies = json.loads(cookie_data)
                await self._context.add_cookies(cookies)
            else:
                print("Cookie格式不是JSON，跳过")
                return False
            await self._page.goto(self.BASE, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(3)
            return await self._is_logged_in()
        except Exception as e:
            print(f"Cookie恢复失败: {e}")
            return False

    async def login_with_password(self, username: str, password: str) -> bool:
        try:
            await self._page.goto(self.LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(2)
            pwd_tab = self._page.locator("text=密码登录").first
            if await pwd_tab.count() > 0:
                await pwd_tab.click()
                await asyncio.sleep(1)
            await self._page.fill(
                'input[placeholder*="手机号"], input[placeholder*="邮箱"], input[name="username"]',
                username
            )
            await asyncio.sleep(0.5)
            await self._page.fill('input[type="password"]', password)
            await asyncio.sleep(0.5)
            await self._page.click('.login-btn-modal, button:has-text("登录")')
            await self._page.wait_for_load_state("domcontentloaded", timeout=60000)
            await asyncio.sleep(3)
            return await self._is_logged_in()
        except Exception as e:
            print(f"密码登录失败: {e}")
            return False

    async def _is_logged_in(self) -> bool:
        try:
            balance_el = self._page.locator("text=账户余额").first
            return await balance_el.count() > 0
        except Exception:
            return False

    async def get_cookies_json(self) -> str:
        cookies = await self._context.cookies()
        return json.dumps(cookies, ensure_ascii=False)

    async def fetch_all(self, tasks: list = None) -> dict:
        if tasks is None:
            tasks = ["balance", "plans", "notes"]

        self._captured = {}

        if "balance" in tasks:
            await self._page.goto(self.BASE, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(3)

        if "plans" in tasks:
            await self._page.goto(
                f"{self.BASE}/aurora/ad/manage/campaign",
                wait_until="domcontentloaded", timeout=60000
            )
            await asyncio.sleep(3)

            # 点标准投tab（JS强制点击，绕过SVG遮挡）
            std_tab = self._page.locator("text=标准投").first
            if await std_tab.count() > 0:
                await std_tab.evaluate("el => el.click()")
                await asyncio.sleep(2)

            # 点计划tab
            plan_tab = self._page.locator(
                ".d-menu-horizontal-icon:has-text('计划'), [class*='menu']:has-text('计划')"
            ).first
            if await plan_tab.count() > 0:
                await plan_tab.evaluate("el => el.click()")
                await asyncio.sleep(3)

            await self._paginate_plans()

        if "notes" in tasks:
            await self._page.goto(
                f"{self.BASE}/aurora/ad/manage/campaign",
                wait_until="domcontentloaded", timeout=60000
            )
            await asyncio.sleep(2)

            creative_tab = self._page.locator(
                ".d-menu-horizontal-icon:has-text('创意'), [class*='menu']:has-text('创意')"
            ).first
            if await creative_tab.count() > 0:
                await creative_tab.evaluate("el => el.click()")
                await asyncio.sleep(3)

        return {
            "balance": self._captured.get("balance", {}),
            "plans": self._captured.get("plans", []),
            "notes": self._captured.get("notes", []),
            "scraped_at": datetime.now().isoformat(),
        }

    async def _paginate_plans(self):
        page_num = 1
        while True:
            await asyncio.sleep(2)
            next_btn = self._page.locator(
                ".d-pagination__next:not(.is-disabled), "
                "button[aria-label='下一页']:not([disabled])"
            ).first
            if await next_btn.count() == 0:
                break
            is_disabled = await next_btn.get_attribute("disabled")
            if is_disabled is not None:
                break
            await next_btn.click()
            page_num += 1
            await asyncio.sleep(2)
            if page_num > 20:
                break

    def _parse_plan(self, item: dict) -> dict:
        agg = item.get("data", {})
        return {
            "plan_id": str(item.get("campaignId", "")),
            "plan_name": item.get("campaignName", ""),
            "status": str(item.get("campaignFilterState", "")),
            "audit_status": str(item.get("creativityState", "")),
            "spend": _f(agg.get("fee", 0)),
            "impression": _i(agg.get("impression", 0)),
            "click": _i(agg.get("click", 0)),
            "ctr": _f(str(agg.get("ctr", "0")).replace("%", "")),
            "roi": _f(agg.get("roi", 0)),
            "leads": _i(agg.get("leads", 0)),
            "cost_per_lead": _f(agg.get("leadsCpl", 0)),
            "valid_leads": _i(agg.get("validLeads", 0)),
            "goods_order": _i(agg.get("goodsOrder", 0)),
            "revenue": _f(agg.get("rgmv", 0)),
            "message_consult": _i(agg.get("messageConsult", 0)),
            "raw_data": item,
        }

    def _parse_creative(self, item: dict) -> dict:
        agg = item.get("aggregationData", {})
        return {
            "note_id": str(item.get("noteId") or item.get("creativeId") or item.get("id", "")),
            "title": item.get("creativeName", "") or item.get("noteName", ""),
            "status": item.get("creativeStatus", ""),
            "audit_status": item.get("auditStatus", ""),
            "spend": _f(agg.get("fee", 0)),
            "impression": _i(agg.get("impression", 0)),
            "click": _i(agg.get("click", 0)),
            "ctr": _f(str(agg.get("ctr", "0")).replace("%", "")),
            "cpm": _f(agg.get("cpm", 0)),
            "roi": _f(agg.get("roi", 0)),
            "leads": _i(agg.get("leads", 0)),
            "cost_per_lead": _f(agg.get("leadsCpl", 0)),
            "goods_order": _i(agg.get("goodsOrder", 0)),
            "revenue": _f(agg.get("rgmv", 0)),
            "raw_data": item,
        }


def _f(v) -> float:
    try:
        return float(str(v).replace(",", "").replace("%", "").strip())
    except Exception:
        return 0.0


def _i(v) -> int:
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return 0
