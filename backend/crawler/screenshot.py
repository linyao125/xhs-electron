"""
截屏服务
- 余额告警时自动截屏（附账户名+余额+时间水印）
- 支持手动按需截屏
"""
import os
import uuid
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io

SCREENSHOT_DIR = Path("/opt/xhs-ad-assistant/screenshots")
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


async def take_and_annotate(
    page,
    account_name: str,
    description: str,
    trigger: str = "manual",
) -> dict:
    """
    对当前页面截图，添加水印文字，保存到文件
    返回文件路径和文件名
    """
    # 1. Playwright 截图到内存
    png_bytes = await page.screenshot(full_page=False)

    # 2. Pillow 添加水印
    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    annotated = _add_watermark(img, account_name, description)

    # 3. 生成文件名
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = account_name.replace("/", "_").replace(" ", "_")
    file_name = f"{safe_name}_{trigger}_{ts}.png"
    file_path = SCREENSHOT_DIR / file_name

    # 4. 保存
    annotated.save(str(file_path), "PNG")

    return {
        "file_path": str(file_path),
        "file_name": file_name,
    }


def _add_watermark(img: Image.Image, account_name: str, description: str) -> Image.Image:
    """在截图右上角和底部添加信息标注"""
    draw = ImageDraw.Draw(img)
    w, h = img.size

    ts_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"账户：{account_name}",
        description,
        ts_str,
    ]

    # 尝试加载字体，失败则用默认
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
        font_small = font

    # 底部半透明黑底
    bar_h = 28 * len(lines) + 16
    overlay = Image.new("RGBA", (w, bar_h), (0, 0, 0, 180))
    img.paste(overlay, (0, h - bar_h), overlay)

    # 写文字
    y = h - bar_h + 8
    for i, line in enumerate(lines):
        f = font if i == 0 else font_small
        draw.text((12, y), line, fill=(255, 255, 255, 255), font=f)
        y += 26

    # 右上角红色警示框（余额告警时）
    if "余额" in description and "低于" in description:
        box_w, box_h = 220, 36
        box = Image.new("RGBA", (box_w, box_h), (220, 38, 38, 220))
        img.paste(box, (w - box_w - 12, 12), box)
        draw.text((w - box_w, 20), "⚠ 余额不足，请充值", fill=(255, 255, 255), font=font_small)

    return img


def get_screenshot_bytes(file_path: str) -> bytes:
    """读取截图文件返回字节，用于前端下载"""
    with open(file_path, "rb") as f:
        return f.read()
