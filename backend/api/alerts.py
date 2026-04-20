from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, desc
from backend.core.db import get_db
from backend.models.database import Alert

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/")
async def list_alerts(unread_only: bool = False, limit: int = 50,
                       db: AsyncSession = Depends(get_db)):
    q = select(Alert).order_by(desc(Alert.created_at)).limit(limit)
    if unread_only:
        q = q.where(Alert.is_read == False)
    result = await db.execute(q)
    alerts = result.scalars().all()
    return [
        {
            "id": a.id,
            "account_id": a.account_id,
            "alert_type": a.alert_type,
            "message": a.message,
            "current_value": a.current_value,
            "threshold_value": a.threshold_value,
            "is_read": a.is_read,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts
    ]


@router.post("/read/{alert_id}")
async def mark_read(alert_id: str, db: AsyncSession = Depends(get_db)):
    await db.execute(
        update(Alert).where(Alert.id == alert_id).values(is_read=True)
    )
    return {"ok": True}


@router.post("/read-all")
async def mark_all_read(db: AsyncSession = Depends(get_db)):
    await db.execute(update(Alert).values(is_read=True))
    return {"ok": True}
