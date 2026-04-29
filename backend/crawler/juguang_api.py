"""
聚光平台 API 直接调用爬虫
不需要 Playwright，直接复用浏览器 Cookie
速度快10倍，稳定性高10倍
"""
import httpx
import json
from datetime import datetime, timedelta
from typing import Optional


class JuguangAPI:
    BASE = "https://ad.xiaohongshu.com"

    # 计划列表需要的数据列
    PLAN_COLUMNS = [
        "campaignName", "campaignFilterStateList", "combineAuditStatus",
        "labelTypeList", "fee", "roi", "click", "ctr", "leads", "leadsCpl",
        "impression", "acp", "goodsOrder", "goodsOrderRate", "goodsVisit",
        "rgmv", "successGoodsOrder", "messageConsult", "validLeads",
        "validLeadsCpl", "initiativeMessage", "initiativeMessageCpl",
    ]

    # 创意列表需要的数据列
    CREATIVE_COLUMNS = [
        "creativeName", "creativeStatus", "auditStatus", "fee", "impression",
        "click", "ctr", "acp", "cpm", "roi", "leads", "leadsCpl",
        "goodsOrder", "goodsVisit", "rgmv",
    ]

    def __init__(self, cookie: str):
        self.cookie = cookie
        self.headers = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Content-Type": "application/json",
            "Cookie": cookie,
            "Origin": "https://ad.xiaohongshu.com",
            "Referer": "https://ad.xiaohongshu.com/aurora/ad/manage/campaign",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
            "xsecappid": "aurora-shell",
        }

    async def get_balance(self, seller_id: str = None) -> dict:
        """
        获取账户余额
        API: GET /api/leona/rtb/account/balance?vSellerId=xxx
        金额单位是分，除以100转元
        """
        async with httpx.AsyncClient(verify=False, timeout=30) as client:
            # 构建URL，seller_id可选
            if seller_id:
                url = f"{self.BASE}/api/leona/rtb/account/balance?vSellerId={seller_id}"
            else:
                # 尝试从Cookie解析
                cookie_uid = self._get_seller_id_from_cookie()
                # 先尝试不带参数
                url = f"{self.BASE}/api/leona/rtb/account/balance"

            r = await client.get(url, headers=self.headers)
            try:
                data = r.json()
            except Exception:
                # 返回不是JSON，可能需要seller_id
                if not seller_id:
                    cookie_uid = self._get_seller_id_from_cookie()
                    if cookie_uid:
                        r2 = await client.get(
                            f"{self.BASE}/api/leona/rtb/account/balance?vSellerId={cookie_uid}",
                            headers=self.headers,
                        )
                        try:
                            data = r2.json()
                        except Exception:
                            return {"balance": 0, "daily_budget": 0, "daily_cost": 0}
                    else:
                        return {"balance": 0, "daily_budget": 0, "daily_cost": 0}
                else:
                    return {"balance": 0, "daily_budget": 0, "daily_cost": 0}

            if data.get("success"):
                d = data.get("data", {})
                return {
                    "balance": d.get("availableBalance", 0) / 100,
                    "daily_budget": d.get("accountBudget", 0) / 100,
                    "daily_cost": d.get("dayToSpending", 0) / 100,
                    "total_balance": d.get("totalBalance", 0) / 100,
                }
            return {"balance": 0, "daily_budget": 0, "daily_cost": 0}

    def _get_seller_id_from_cookie(self) -> str:
        """从Cookie字符串里提取 x-user-id-ad 的值"""
        for part in self.cookie.split(";"):
            part = part.strip()
            if part.startswith("x-user-id-ad.xiaohongshu.com="):
                return part.split("=", 1)[1].strip()
        return ""

    async def get_seller_id(self) -> str:
        """
        通过API获取真实的vSellerId
        从 /api/leona/index/get_account 接口获取，或者直接读Cookie里的用户ID
        注意：vSellerId 和 x-user-id-ad 可能不同，需要单独获取
        """
        async with httpx.AsyncClient(verify=False, timeout=30) as client:
            r = await client.get(
                f"{self.BASE}/api/leona/rtb/account/balance",
                headers=self.headers,
            )
            # 尝试不带参数，看是否能拿到当前账户余额
            try:
                data = r.json()
                if data.get("success"):
                    return ""  # 说明不需要seller_id
            except Exception:
                pass
        return self._get_seller_id_from_cookie()

    async def get_plans(self, date: str = None, page_size: int = 100) -> list:
        """获取计划列表"""
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        all_plans = []
        page = 1

        async with httpx.AsyncClient(verify=False, timeout=30) as client:
            while True:
                payload = {
                    "columns": self.PLAN_COLUMNS,
                    "dataCaliber": 0,
                    "startTime": date,
                    "endTime": date,
                    "pageNum": page,
                    "pageSize": page_size,
                    "source": "web",
                }
                r = await client.post(
                    f"{self.BASE}/api/leona/rtb/campaign/list",
                    headers=self.headers,
                    json=payload,
                )
                data = r.json()
                if not data.get("success"):
                    break

                items = data.get("data", {}).get("list", [])
                if not items:
                    break

                for item in items:
                    all_plans.append(self._parse_plan(item))

                total_page = data.get("data", {}).get("totalPage", 1)
                if page >= total_page:
                    break
                page += 1

        return all_plans

    async def get_creatives(self, date: str = None, page_size: int = 100) -> list:
        """获取创意（笔记）列表"""
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        all_creatives = []
        page = 1

        async with httpx.AsyncClient(verify=False, timeout=30) as client:
            while True:
                payload = {
                    "columns": self.CREATIVE_COLUMNS,
                    "dataCaliber": 0,
                    "startTime": date,
                    "endTime": date,
                    "pageNum": page,
                    "pageSize": page_size,
                    "source": "web",
                }
                r = await client.post(
                    f"{self.BASE}/api/leona/rtb/creative/list",
                    headers=self.headers,
                    json=payload,
                )
                data = r.json()
                if not data.get("success"):
                    break

                items = data.get("data", {}).get("list", [])
                if not items:
                    break

                for item in items:
                    all_creatives.append(self._parse_creative(item))

                total_page = data.get("data", {}).get("totalPage", 1)
                if page >= total_page:
                    break
                page += 1

        return all_creatives

    async def get_keywords(self, date: str = None) -> list:
        """获取关键词列表"""
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        async with httpx.AsyncClient(verify=False, timeout=30) as client:
            payload = {
                "columns": ["keyword", "status", "fee", "leads", "leadsCpl",
                            "click", "ctr", "impression"],
                "dataCaliber": 0,
                "startTime": date,
                "endTime": date,
                "pageNum": 1,
                "pageSize": 200,
                "source": "web",
            }
            r = await client.post(
                f"{self.BASE}/api/leona/rtb/keyword/list",
                headers=self.headers,
                json=payload,
            )
            data = r.json()
            if not data.get("success"):
                return []
            return data.get("data", {}).get("list", [])

    def _parse_plan(self, item: dict) -> dict:
        """解析计划数据"""
        agg = item.get("aggregationData", {})
        return {
            "plan_id": str(item.get("id", "")),
            "plan_name": item.get("campaignName", ""),
            "status": item.get("campaignFilterStateList", [""])[0] if item.get("campaignFilterStateList") else "",
            "audit_status": item.get("combineAuditStatus", ""),
            "spend": _float(agg.get("fee", 0)),
            "impression": _int(agg.get("impression", 0)),
            "click": _int(agg.get("click", 0)),
            "ctr": _float(agg.get("ctr", "0").replace("%", "")),
            "roi": _float(agg.get("roi", 0)),
            "leads": _int(agg.get("leads", 0)),
            "cost_per_lead": _float(agg.get("leadsCpl", 0)),
            "valid_leads": _int(agg.get("validLeads", 0)),
            "valid_lead_cost": _float(agg.get("validLeadsCpl", 0)),
            "goods_order": _int(agg.get("goodsOrder", 0)),
            "revenue": _float(agg.get("rgmv", 0)),
            "message_consult": _int(agg.get("messageConsult", 0)),
            "initiative_message": _int(agg.get("initiativeMessage", 0)),
            "initiative_message_cost": _float(agg.get("initiativeMessageCpl", 0)),
        }

    def _parse_creative(self, item: dict) -> dict:
        """解析创意数据"""
        agg = item.get("aggregationData", {})
        return {
            "note_id": str(item.get("noteId", item.get("creativeId", ""))),
            "title": item.get("creativeName", ""),
            "status": item.get("creativeStatus", ""),
            "audit_status": item.get("auditStatus", ""),
            "spend": _float(agg.get("fee", 0)),
            "impression": _int(agg.get("impression", 0)),
            "click": _int(agg.get("click", 0)),
            "ctr": _float(agg.get("ctr", "0").replace("%", "")),
            "cpm": _float(agg.get("cpm", 0)),
            "roi": _float(agg.get("roi", 0)),
            "leads": _int(agg.get("leads", 0)),
            "cost_per_lead": _float(agg.get("leadsCpl", 0)),
            "goods_order": _int(agg.get("goodsOrder", 0)),
            "revenue": _float(agg.get("rgmv", 0)),
        }


def _float(v) -> float:
    try:
        return float(str(v).replace(",", "").replace("%", "").strip())
    except Exception:
        return 0.0


def _int(v) -> int:
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return 0
