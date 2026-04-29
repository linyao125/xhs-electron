"""
测试：用Playwright拦截聚光API请求
运行方式：python test_intercept.py
会弹出浏览器，登录后自动抓取计划列表数据
"""
import asyncio
import json
from playwright.async_api import async_playwright


async def main():
    captured = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        # 拦截所有API响应
        async def handle_response(response):
            url = response.url
            if "api/leona/rtb/campaign/list" in url:
                try:
                    data = await response.json()
                    if data.get("success"):
                        items = data.get("data", {}).get("list", [])
                        print(f"[拦截] 计划列表: {len(items)} 个")
                        for item in items[:3]:
                            agg = item.get("aggregationData", {})
                            print(f"  - {item.get('campaignName', '')} | "
                                  f"消耗:{agg.get('fee','0')} | "
                                  f"ROI:{agg.get('roi','0')}")
                        captured.extend(items)
                except Exception as e:
                    print(f"解析失败: {e}")

            elif "account/balance" in url:
                try:
                    data = await response.json()
                    if data.get("success"):
                        d = data.get("data", {})
                        balance = d.get("availableBalance", 0) / 100
                        daily_cost = d.get("dayToSpending", 0) / 100
                        print(f"[拦截] 余额: ¥{balance} | 日消耗: ¥{daily_cost}")
                except Exception as e:
                    print(f"余额解析失败: {e}")

        page.on("response", handle_response)

        # 打开聚光
        await page.goto("https://ad.xiaohongshu.com", wait_until="networkidle")
        print("请在浏览器里登录，然后进入计划列表页...")
        print("程序会自动拦截数据，按Ctrl+C结束")

        # 等待用户操作
        try:
            await asyncio.sleep(120)  # 等2分钟
        except KeyboardInterrupt:
            pass

        print(f"\n共拦截到 {len(captured)} 个计划")
        if captured:
            print("保存到 captured_plans.json")
            with open("captured_plans.json", "w", encoding="utf-8") as f:
                json.dump(captured, f, ensure_ascii=False, indent=2)

        await browser.close()


asyncio.run(main())
