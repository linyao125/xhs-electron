"""
IP 白名单中间件
只有你自己的 IP 能访问，其他全部 403
白名单在 .env 中配置：ALLOWED_IPS=1.2.3.4,5.6.7.8
"""
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from backend.core.config import settings


class IPGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 健康检查不过滤
        if request.url.path == "/health":
            return await call_next(request)

        # 获取真实IP（考虑 Nginx 代理）
        client_ip = (
            request.headers.get("X-Real-IP")
            or request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else "")
        )

        allowed = settings.ALLOWED_IPS
        # 空列表 = 不限制（开发模式）
        if allowed and client_ip not in allowed:
            return JSONResponse(
                status_code=403,
                content={"detail": f"IP {client_ip} 未在白名单中"}
            )

        return await call_next(request)
