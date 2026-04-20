"""
操作审计日志
记录每次查看了哪个账户的数据，写入数据库
"""
from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.sql import func
from backend.models.database import Base
import uuid


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    action = Column(String(50), comment="view_account/run_scrape/run_analysis/download_screenshot")
    target_id = Column(String, nullable=True, comment="操作对象ID（账户ID或分析ID）")
    target_name = Column(String(200), nullable=True, comment="操作对象名称（加密存储）")
    ip_address = Column(String(50), nullable=True)
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


async def log_action(db, action: str, target_id: str = None,
                     target_name: str = None, ip: str = None, detail: str = None):
    from backend.core.encryption import enc
    log = AuditLog(
        action=action,
        target_id=target_id,
        target_name=enc(target_name) if target_name else None,
        ip_address=ip,
        detail=detail,
    )
    db.add(log)
