from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from pydantic import BaseModel
from typing import Optional, List
from backend.core.db import get_db
from backend.core.security import encrypt_password, decrypt_password
from backend.models.database import Account
import uuid

router = APIRouter(prefix="/accounts", tags=["accounts"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class AccountCreate(BaseModel):
    name: str
    platform: str = "juguang"
    username: str
    password: str
    balance_threshold: float = 500.0
    cost_target: Optional[float] = None
    roi_target: Optional[float] = None
    notes: Optional[str] = None


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    balance_threshold: Optional[float] = None
    cost_target: Optional[float] = None
    roi_target: Optional[float] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class AccountOut(BaseModel):
    id: str
    name: str
    platform: str
    username: str
    balance_threshold: float
    cost_target: Optional[float]
    roi_target: Optional[float]
    notes: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


# ── Routes ───────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[AccountOut])
async def list_accounts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Account).where(Account.is_active == True).order_by(Account.created_at)
    )
    return result.scalars().all()


@router.post("/", response_model=AccountOut)
async def create_account(data: AccountCreate, db: AsyncSession = Depends(get_db)):
    account = Account(
        id=str(uuid.uuid4()),
        name=data.name,
        platform=data.platform,
        username=data.username,
        password=encrypt_password(data.password),
        balance_threshold=data.balance_threshold,
        cost_target=data.cost_target,
        roi_target=data.roi_target,
        notes=data.notes,
    )
    db.add(account)
    await db.flush()
    return account


@router.get("/{account_id}", response_model=AccountOut)
async def get_account(account_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账户不存在")
    return account


@router.patch("/{account_id}", response_model=AccountOut)
async def update_account(account_id: str, data: AccountUpdate,
                          db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账户不存在")

    update_data = data.model_dump(exclude_unset=True)
    if "password" in update_data:
        update_data["password"] = encrypt_password(update_data["password"])

    for k, v in update_data.items():
        setattr(account, k, v)

    await db.flush()
    return account


@router.delete("/{account_id}")
async def delete_account(account_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账户不存在")
    account.is_active = False
    return {"ok": True}
