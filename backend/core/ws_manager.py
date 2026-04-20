from fastapi import WebSocket
from typing import Dict, List
import json
import asyncio


class ConnectionManager:
    def __init__(self):
        # 所有活跃的 WS 连接
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        """向所有连接的客户端广播消息"""
        data = json.dumps(message, ensure_ascii=False)
        dead = []
        for ws in self.active_connections:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def send_alert(self, account_name, account_id, alert_type,
                         message, current_value, threshold_value,
                         screenshot_id=None):
        """发送告警消息（含截屏ID，前端可直接下载）"""
        await self.broadcast({
            "type": "alert",
            "alert_type": alert_type,
            "account_id": account_id,
            "account_name": account_name,
            "message": message,
            "current_value": current_value,
            "threshold_value": threshold_value,
            "screenshot_id": screenshot_id,
        })

    async def send_scrape_progress(self, account_id: str, account_name: str,
                                    step: str, status: str, detail: str = ""):
        """发送抓取进度"""
        await self.broadcast({
            "type": "scrape_progress",
            "account_id": account_id,
            "account_name": account_name,
            "step": step,
            "status": status,  # running / done / error
            "detail": detail,
        })

    async def send_analysis_done(self, account_id: str, analysis_id: str,
                                  analysis_type: str):
        """AI分析完成通知"""
        await self.broadcast({
            "type": "analysis_done",
            "account_id": account_id,
            "analysis_id": analysis_id,
            "analysis_type": analysis_type,
        })


manager = ConnectionManager()
