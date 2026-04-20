"""
千帆推广平台爬虫（小红书千帆推广）
截图确认的选择器，与聚光共用同款组件库
"""
import asyncio
from playwright.async_api import async_playwright, BrowserContext
from typing import Optional
from backend.crawler.juguang import _parse_float, _parse_int


class QianfanCrawler:
    BASE_URL = "https://ad.xiaohongshu.com"   # 千帆和聚光同域名，路径不同
    # 如果实际是独立域名，改为：https://qianfan.xiaohongshu.com

    def __init__(self, headless: bool = True):
        self.headless = headless
        self._playwright = None
        self._browser = None
        self._context: Optional[BrowserContext] = None
        self._page = None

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

    async def __aexit__(self, *_):
        if self._context: await self._context.close()
        if self._browser: await self._browser.close()
        if self._playwright: await self._playwright.stop()

    async def restore_session(self, cookie_data: list) -> bool:
        try:
            await self._context.add_cookies(cookie_data)
            await self._page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)
            return await self._page.locator("h5.num-info").count() > 0
        except Exception:
            return False

    async def login(self, username: str, password: str) -> bool:
        """千帆登录流程与聚光相同"""
        try:
            await self._page.goto(f"{self.BASE_URL}/login", timeout=30000)
            await asyncio.sleep(2)
            pwd_tab = self._page.locator("text=密码登录").first
            if await pwd_tab.count() > 0:
                await pwd_tab.click()
                await asyncio.sleep(1)
            await self._page.fill('input[placeholder*="手机号"]', username)
            await asyncio.sleep(0.5)
            await self._page.fill('input[type="password"]', password)
            await asyncio.sleep(0.5)
            await self._page.click('button[type="submit"]')
            await self._page.wait_for_load_state("networkidle", timeout=20000)
            await asyncio.sleep(2)
            return await self._page.locator("h5.num-info").count() > 0
        except Exception as e:
            print(f"千帆登录异常: {e}")
            return False

    async def get_cookies(self) -> list:
        return await self._context.cookies()

    async def get_balance(self) -> dict:
        """
        余额条：账户余额(元) / 日预算(元) / 日消耗(元) / 消耗进度
        选择器与聚光完全相同：h5.num-info
        """
        await self._page.goto(self.BASE_URL, wait_until="networkidle", timeout=20000)
        await asyncio.sleep(2)

        items = self._page.locator("h5.num-info")
        count = await items.count()
        if count == 0:
            raise Exception("未找到余额元素")

        return {
            "balance": _parse_float(await items.nth(0).inner_text()) or 0,
            "daily_budget": _parse_float(await items.nth(1).inner_text()) if count > 1 else None,
            "daily_cost": _parse_float(await items.nth(2).inner_text()) if count > 2 else None,
        }

    async def get_plans(self) -> list:
        """
        千帆计划列表
        截图p11/p12确认列：计划名称/操作/直播快投状态/出价/消耗/7日ROI/7日总支付金额/7日总订单量
        """
        await self._page.goto(self.BASE_URL, wait_until="networkidle", timeout=20000)
        await asyncio.sleep(2)

        # 千帆导航：推广 → 计划
        plan_nav = self._page.locator("text=计划").first
        if await plan_nav.count() > 0:
            await plan_nav.click()
            await asyncio.sleep(2)

        await self._page.wait_for_selector("table tbody tr", timeout=10000)
        await asyncio.sleep(1)

        rows = await self._page.locator("table tbody tr").all()
        plans = []

        for row in rows:
            try:
                plan = {}

                # 计划名称（截图p11确认：div[class*='campaign-name'] a）
                name_el = row.locator("div[class*='campaign-name'] a, .campaign-name a").first
                if await name_el.count() > 0:
                    plan["plan_name"] = (await name_el.inner_text()).strip()
                else:
                    continue

                # 计划ID
                id_el = row.locator(".standard-info, [class*='id']").first
                if await id_el.count() > 0:
                    plan["plan_id"] = (await id_el.inner_text()).replace("ID:", "").strip()

                # 开关
                toggle = row.locator(".d-switch").first
                if await toggle.count() > 0:
                    plan["is_active"] = await toggle.is_checked()

                # 数字列（按截图列序）
                tds = await row.locator("td").all()
                td_texts = [(await td.inner_text()).strip() for td in tds]

                # 千帆商消列序（截图p12）：
                # 计划名/操作/快投状态/出价/消耗/7日ROI/7日总支付金额/7日总订单量
                plan["bid_price"] = _parse_float(td_texts[3]) if len(td_texts) > 3 else None
                plan["spend"] = _parse_float(td_texts[4]) if len(td_texts) > 4 else None
                plan["roi"] = _parse_float(td_texts[5]) if len(td_texts) > 5 else None
                plan["revenue"] = _parse_float(td_texts[6]) if len(td_texts) > 6 else None
                plan["orders"] = _parse_int(td_texts[7]) if len(td_texts) > 7 else 0

                plan["raw_data"] = {"td_texts": td_texts}
                plans.append(plan)

            except Exception as e:
                print(f"千帆计划行解析异常: {e}")
                continue

        return plans

    async def get_notes(self) -> list:
        """
        千帆创意列表（内容广场模式）
        截图p7/p8：卡片布局，有封面/标题/互动数据
        """
        await self._page.goto(self.BASE_URL, wait_until="networkidle", timeout=20000)
        await asyncio.sleep(2)

        # 千帆：推广 → 创意
        creative_nav = self._page.locator("text=创意").first
        if await creative_nav.count() > 0:
            await creative_nav.click()
            await asyncio.sleep(2)

        # 尝试内容广场（千帆用卡片布局）
        content_square = self._page.locator("text=内容广场").first
        if await content_square.count() > 0:
            await content_square.click()
            await asyncio.sleep(2)

        notes = []

        # 千帆内容广场是卡片布局（截图p7/p8确认）
        cards = self._page.locator(
            ".note-image-list .note-image-item, "
            "div[class*='note-item'], "
            "div[class*='content-item']"
        )
        count = await cards.count()

        if count == 0:
            # fallback到表格布局（部分情况）
            return await self._get_notes_table()

        for i in range(count):
            try:
                card = cards.nth(i)
                note = {}

                # 封面
                img = card.locator("img").first
                if await img.count() > 0:
                    note["cover_url"] = await img.get_attribute("src") or ""

                # 标题
                title_el = card.locator(
                    "[class*='title'], .note-title, span[class*='title']"
                ).first
                if await title_el.count() > 0:
                    note["title"] = (await title_el.inner_text()).strip()

                # 互动数据（点赞/收藏/评论/阅读）
                stats = card.locator("[class*='stat'], [class*='count'], [class*='num']")
                stat_count = await stats.count()
                stat_texts = []
                for j in range(stat_count):
                    stat_texts.append((await stats.nth(j).inner_text()).strip())

                if len(stat_texts) >= 3:
                    note["views"] = _parse_int(stat_texts[0])
                    note["likes"] = _parse_int(stat_texts[1])
                    note["collects"] = _parse_int(stat_texts[2])
                    if len(stat_texts) >= 4:
                        note["comments"] = _parse_int(stat_texts[3])

                if note.get("title"):
                    notes.append(note)

            except Exception as e:
                print(f"千帆笔记卡片解析异常: {e}")

        return notes

    async def _get_notes_table(self) -> list:
        """fallback：表格布局的笔记列表"""
        try:
            await self._page.wait_for_selector("table tbody tr", timeout=5000)
            rows = await self._page.locator("table tbody tr").all()
            notes = []
            for row in rows:
                tds = await row.locator("td").all()
                td_texts = [(await td.inner_text()).strip() for td in tds]
                if len(td_texts) < 2:
                    continue
                img = row.locator("img").first
                note = {
                    "title": td_texts[0] if td_texts else "",
                    "cover_url": (await img.get_attribute("src")) if await img.count() > 0 else "",
                    "spend": _parse_float(td_texts[2]) if len(td_texts) > 2 else None,
                    "raw_data": {"td_texts": td_texts}
                }
                if note["title"]:
                    notes.append(note)
            return notes
        except Exception:
            return []

    async def search_competitor_notes(self, keyword: str, limit: int = 20) -> list:
        """
        千帆内容广场搜索竞品（截图p7/p8：有搜索框，筛选卡片）
        """
        await self._page.goto(self.BASE_URL, wait_until="networkidle", timeout=20000)
        await asyncio.sleep(2)

        # 进入内容广场
        creative_tab = self._page.locator("text=创意").first
        if await creative_tab.count() > 0:
            await creative_tab.click()
            await asyncio.sleep(1)
        content_tab = self._page.locator("text=内容广场").first
        if await content_tab.count() > 0:
            await content_tab.click()
            await asyncio.sleep(2)

        # 搜索框（截图p8确认有搜索框）
        search_box = self._page.locator("input[placeholder*='搜索'], input.search-input").first
        if await search_box.count() > 0:
            await search_box.fill(keyword)
            await search_box.press("Enter")
            await asyncio.sleep(3)

        # 抓取卡片（复用get_notes逻辑）
        cards = self._page.locator(
            ".note-image-list .note-image-item, div[class*='note-image-item']"
        )
        count = min(await cards.count(), limit)
        results = []

        for i in range(count):
            try:
                card = cards.nth(i)
                note = {"keyword": keyword, "rank_position": i + 1}

                img = card.locator("img").first
                if await img.count() > 0:
                    note["cover_url"] = await img.get_attribute("src") or ""

                title_el = card.locator("[class*='title']").first
                if await title_el.count() > 0:
                    note["title"] = (await title_el.inner_text()).strip()

                # 互动数（截图p7确认：阅读/点赞/收藏/评论）
                nums = card.locator("span[class*='count'], [class*='num']")
                nc = await nums.count()
                num_texts = [(await nums.nth(j).inner_text()).strip() for j in range(nc)]
                if num_texts:
                    note["views"] = _parse_int(num_texts[0]) if nc > 0 else 0
                    note["likes"] = _parse_int(num_texts[1]) if nc > 1 else 0
                    note["collects"] = _parse_int(num_texts[2]) if nc > 2 else 0
                    note["comments"] = _parse_int(num_texts[3]) if nc > 3 else 0

                if note.get("title"):
                    results.append(note)
            except Exception:
                continue

        return results

    async def screenshot_bytes(self) -> bytes:
        return await self._page.screenshot(full_page=False)
