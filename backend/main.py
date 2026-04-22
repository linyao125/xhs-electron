from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from backend.core.config import settings
from backend.core.db import init_db, engine
from backend.core.ws_manager import manager
from backend.core.ip_guard import IPGuardMiddleware
from backend.api import accounts, scrape, alerts
from backend.api.analysis import router as analysis_router
from backend.api.data import notes_router, plans_router
from backend.api.competitor import router as competitor_router
from backend.api.screenshots import router as screenshots_router
from backend.api.knowledge import router as knowledge_router
from backend.api.memory import router as memory_router, AccountMemory
from backend.api.chat import router as chat_router, ChatMessage
from backend.models.database import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 建表（含新增表）
    from backend.knowledge.models import KnowledgeDoc, KnowledgeChunk, LearningNote
    from backend.core.audit import AuditLog
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="小红书投流助手", version="2.0.0", lifespan=lifespan)

# IP白名单（本地App模式下设为空，不限制）
if settings.ALLOWED_IPS:
    app.add_middleware(IPGuardMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS_LIST + ["app://.", "file://"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounts.router, prefix="/api")
app.include_router(scrape.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(analysis_router, prefix="/api")
app.include_router(notes_router, prefix="/api")
app.include_router(plans_router, prefix="/api")
app.include_router(competitor_router, prefix="/api")
app.include_router(screenshots_router, prefix="/api")
app.include_router(knowledge_router, prefix="/api")
app.include_router(memory_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.0", "mode": "local"}
