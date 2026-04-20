"""
竞品笔记抓取：在小红书搜索关键词，抓取前N条笔记数据
[需适配] 选择器部分需根据实际页面调整
"""
import asyncio
from playwright.async_api import async_playwright


class CompetitorCrawler:
    SEARCH_URL = "https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes"

    def __init__(self, headless: bool = True):
        self.headless = headless

    async def search_notes(self, keyword: str, limit: int = 20,
                            cookie_data: list = None) -> list:
        """
        搜索关键词，抓取前 limit 条笔记
        返回笔记数据列表
        """
        results = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=self.headless,
                args=["--no-sandbox", "--disable-setuid-sandbox",
                      "--disable-blink-features=AutomationControlled"],
            )
            context = await browser.new_context(
                viewport={"width": 1440, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                locale="zh-CN",
            )

            # 复用 Cookie（避免被识别为未登录）
            if cookie_data:
                await context.add_cookies(cookie_data)

            page = await context.new_page()

            try:
                url = self.SEARCH_URL.format(keyword=keyword)
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(3)

                # [需适配] 等待笔记卡片加载
                await page.wait_for_selector(
                    ".note-item, .search-result-item, [data-type='note']",
                    timeout=15000
                )
                await asyncio.sleep(1)

                # 滚动加载更多
                for _ in range(3):
                    await page.evaluate("window.scrollBy(0, 800)")
                    await asyncio.sleep(1.5)

                # [需适配] 抓取笔记卡片
                cards = await page.locator(
                    ".note-item, .search-result-item"
                ).all()

                for i, card in enumerate(cards[:limit]):
                    try:
                        note = await _parse_note_card(card, keyword, i + 1)
                        if note:
                            results.append(note)
                    except Exception:
                        continue

            except Exception as e:
                print(f"竞品抓取异常 [{keyword}]: {e}")
            finally:
                await browser.close()

        return results


async def _parse_note_card(card, keyword: str, position: int) -> dict:
    """
    解析单个笔记卡片
    [需适配] 根据实际DOM结构调整选择器
    """
    note = {
        "keyword": keyword,
        "rank_position": position,
        "is_promoted": False,
    }

    try:
        # 标题 [需适配]
        title_el = card.locator(".title, .note-title, span.title").first
        if await title_el.count() > 0:
            note["title"] = (await title_el.inner_text()).strip()

        # 笔记类型（视频/图文） [需适配]
        video_icon = card.locator(".video-icon, [class*='video']").first
        note["note_type"] = "video" if await video_icon.count() > 0 else "image"

        # 封面图 [需适配]
        img_el = card.locator("img").first
        if await img_el.count() > 0:
            note["cover_url"] = await img_el.get_attribute("src") or ""

        # 作者 [需适配]
        author_el = card.locator(".author, .username, .user-name").first
        if await author_el.count() > 0:
            note["author"] = (await author_el.inner_text()).strip()

        # 点赞数 [需适配]
        like_el = card.locator(".like-count, .likes, [class*='like'] span").first
        if await like_el.count() > 0:
            note["likes"] = _parse_count(await like_el.inner_text())

        # 是否推广 [需适配]
        promo_el = card.locator(".promoted, .ad-tag, [class*='advertise']").first
        note["is_promoted"] = await promo_el.count() > 0

        # 笔记链接和ID
        link_el = card.locator("a").first
        if await link_el.count() > 0:
            href = await link_el.get_attribute("href") or ""
            if "/explore/" in href:
                note["note_id"] = href.split("/explore/")[-1].split("?")[0]
            elif "/discovery/item/" in href:
                note["note_id"] = href.split("/discovery/item/")[-1].split("?")[0]

    except Exception:
        pass

    return note if note.get("title") else None


def _parse_count(text: str) -> int:
    try:
        t = (text or "").strip().replace(",", "")
        if "万" in t:
            return int(float(t.replace("万", "")) * 10000)
        return int(t) if t.isdigit() else 0
    except Exception:
        return 0
