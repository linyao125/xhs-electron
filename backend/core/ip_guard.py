from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from backend.core.config import settings


class IPGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/health":
            return await call_next(request)

        client_ip = (
            request.headers.get("X-Real-IP")
            or request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else "")
        )

        allowed = settings.ALLOWED_IPS_LIST
        if allowed and client_ip not in allowed:
            return JSONResponse(
                status_code=403,
                content={"detail": f"IP {client_ip} 未在白名单中"}
            )

        return await call_next(request)
