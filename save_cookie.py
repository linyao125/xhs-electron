"""
一次性登录脚本：手动登录聚光后自动保存Cookie到数据库
之后抓取就不需要每次登录了

使用：python save_cookie.py
"""
import asyncio
import json
import httpx
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8000"


async def main():
    print("=" * 50)
    print("  聚光 Cookie 保存工具")
    print("=" * 50)

    # 先列出账户
    r = httpx.get(f"{BASE}/api/accounts/")
    accounts = r.json()
    if not accounts:
        print("没有账户，请先在系统里添加账户")
        return

    print("\n当前账户：")
    for i, a in enumerate(accounts):
        print(f"  {i+1}. {a['name']} ({a['platform']}) - {a['username']}")

    idx = int(input("\n选择账户编号: ")) - 1
    account = accounts[idx]
    print(f"\n选择了: {account['name']}")

    print("\n正在打开浏览器，请手动登录聚光...")
    print("登录完成后回到这里按回车")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            locale="zh-CN",
        )
        page = await context.new_page()
        await page.goto("https://ad.xiaohongshu.com", wait_until="networkidle")

        input("\n请在浏览器中完成登录，登录成功看到聚光首页后，回到这里按回车...")

        # 检查是否登录成功
        balance_el = page.locator("text=账户余额").first
        if await balance_el.count() == 0:
            print("未检测到登录成功，请确认已登录到聚光首页")
            await browser.close()
            return

        # 保存Cookie
        cookies = await context.cookies()
        cookie_json = json.dumps(cookies, ensure_ascii=False)

        print(f"\n✓ 登录成功，获取到 {len(cookies)} 个Cookie")

        # 存到数据库
        r = httpx.post(f"{BASE}/api/scrape/cookie", json={
            "account_id": account["id"],
            "cookie": cookie_json,
        })
        result = r.json()
        if result.get("ok"):
            print(f"✓ Cookie已保存到账户「{account['name']}」")
        else:
            print(f"✗ 保存失败: {result}")

        await browser.close()

    print("\n完成！现在可以在系统里触发全自动抓取了")
    print("Cookie有效期约7天，过期后重新运行此脚本")


asyncio.run(main())
