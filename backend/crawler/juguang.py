"""
聚光平台爬虫
注意：小红书页面结构会变动，选择器需要根据实际页面调整
此文件提供完整框架，选择器部分标注了 [需适配] 标记
"""
from playwright.async_api import async_playwright, Page, BrowserContext
from typing import Optional
import asyncio
import json


class JuguangCrawler:
    BASE_URL = "https://ad.xiaohongshu.com"  # 聚光平台

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._playwright = None
        self._browser = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            args=["--no-sandbox", "--disable-setuid-sandbox",
                  "--disable-blink-features=AutomationControlled"],
        )
        self._context = await self._browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="zh-CN",
        )
        self._page = await self._context.new_page()
        return self

    async def __aexit__(self, *args):
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def restore_session(self, cookie_data: list) -> bool:
        """尝试复用已保存的Cookie"""
        try:
            await self._context.add_cookies(cookie_data)
            await self._page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)
            # [需适配] 判断是否登录成功的标志元素
            is_logged = await self._page.locator(".account-info, .user-avatar").count() > 0
            return is_logged
        except Exception:
            return False

    async def login(self, username: str, password: str) -> bool:
        """账号密码登录"""
        try:
            await self._page.goto(f"{self.BASE_URL}/login", wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            # [需适配] 根据实际登录页面调整选择器
            # 切换到账号密码登录tab（如果有）
            pwd_tab = self._page.locator("text=密码登录, text=账号登录").first
            if await pwd_tab.count() > 0:
                await pwd_tab.click()
                await asyncio.sleep(1)

            # 输入账号
            await self._page.fill('input[placeholder*="手机号"], input[name="username"]', username)
            await asyncio.sleep(0.5)

            # 输入密码
            await self._page.fill('input[type="password"]', password)
            await asyncio.sleep(0.5)

            # 点击登录
            await self._page.click('button[type="submit"], .login-btn, button:has-text("登录")')
            await asyncio.sleep(3)

            # 等待登录完成
            await self._page.wait_for_load_state("networkidle", timeout=15000)

            # [需适配] 验证登录结果
            current_url = self._page.url
            return self.BASE_URL in current_url and "login" not in current_url

        except Exception as e:
            print(f"登录异常: {e}")
            return False

    async def get_cookies(self) -> list:
        return await self._context.cookies()

    async def screenshot(self, path: str):
        await self._page.screenshot(path=path, full_page=False)

    async def get_balance(self) -> dict:
        """
        获取账户余额
        [需适配] 根据聚光实际页面结构调整
        """
        try:
            # 导航到财务页面
            await self._page.goto(
                f"{self.BASE_URL}/finance/account",
                wait_until="networkidle", timeout=20000
            )
            await asyncio.sleep(2)

            # [需适配] 余额元素选择器
            balance_el = self._page.locator(".balance-amount, .account-balance .amount").first
            balance_text = await balance_el.inner_text()
            balance = float(balance_text.replace("¥", "").replace(",", "").strip())

            # [需适配] 当日消耗（可能在概览页）
            daily_cost = None
            try:
                cost_el = self._page.locator(".today-cost, .daily-consume .value").first
                if await cost_el.count() > 0:
                    cost_text = await cost_el.inner_text()
                    daily_cost = float(cost_text.replace("¥", "").replace(",", "").strip())
            except Exception:
                pass

            return {"balance": balance, "daily_cost": daily_cost}

        except Exception as e:
            raise Exception(f"获取余额失败: {e}")

    async def get_notes(self) -> list:
        """
        获取投放笔记数据
        [需适配] 根据聚光实际表格结构调整
        """
        notes = []
        try:
            await self._page.goto(
                f"{self.BASE_URL}/creative/note",
                wait_until="networkidle", timeout=20000
            )
            await asyncio.sleep(2)

            # [需适配] 等待表格加载
            await self._page.wait_for_selector("table tbody tr, .note-list-item", timeout=10000)

            rows = await self._page.locator("table tbody tr").all()
            for row in rows:
                cells = await row.locator("td").all()
                if len(cells) < 5:
                    continue
                note = {}
                try:
                    # [需适配] 根据实际列顺序调整
                    note["title"] = await cells[0].inner_text()
                    note["status"] = await cells[1].inner_text()
                    note["spend"] = _parse_float(await cells[2].inner_text())
                    note["views"] = _parse_int(await cells[3].inner_text())
                    note["ctr"] = _parse_float(await cells[4].inner_text())
                    note["leads"] = _parse_int(await cells[5].inner_text()) if len(cells) > 5 else 0
                    note["cost_per_lead"] = _parse_float(await cells[6].inner_text()) if len(cells) > 6 else None
                    notes.append(note)
                except Exception:
                    continue

        except Exception as e:
            raise Exception(f"获取笔记数据失败: {e}")

        return notes

    async def get_plans(self) -> list:
        """
        获取投放计划数据
        [需适配] 根据聚光实际页面结构调整
        """
        plans = []
        try:
            await self._page.goto(
                f"{self.BASE_URL}/campaign/plan",
                wait_until="networkidle", timeout=20000
            )
            await asyncio.sleep(2)

            await self._page.wait_for_selector("table tbody tr, .plan-item", timeout=10000)

            rows = await self._page.locator("table tbody tr").all()
            for row in rows:
                cells = await row.locator("td").all()
                if len(cells) < 4:
                    continue
                plan = {}
                try:
                    # [需适配] 根据实际列顺序调整
                    plan["plan_name"] = await cells[0].inner_text()
                    plan["status"] = await cells[1].inner_text()
                    plan["budget"] = _parse_float(await cells[2].inner_text())
                    plan["spend"] = _parse_float(await cells[3].inner_text())
                    plan["leads"] = _parse_int(await cells[4].inner_text()) if len(cells) > 4 else 0
                    plan["cost_per_lead"] = _parse_float(await cells[5].inner_text()) if len(cells) > 5 else None
                    plan["roi"] = _parse_float(await cells[6].inner_text()) if len(cells) > 6 else None
                    plans.append(plan)
                except Exception:
                    continue

        except Exception as e:
            raise Exception(f"获取计划数据失败: {e}")

        return plans

    async def take_screenshot(self, selector: str = None) -> bytes:
        """截图，可指定元素或全页"""
        if selector:
            el = self._page.locator(selector).first
            return await el.screenshot()
        return await self._page.screenshot(full_page=False)


def _parse_float(text: str) -> Optional[float]:
    try:
        return float(text.replace("¥", "").replace(",", "").replace("%", "").strip())
    except Exception:
        return None


def _parse_int(text: str) -> int:
    try:
        t = text.strip().replace(",", "")
        if "万" in t:
            return int(float(t.replace("万", "")) * 10000)
        return int(t)
    except Exception:
        return 0
