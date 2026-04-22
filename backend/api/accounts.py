from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from backend.core.db import get_db
from backend.core.security import encrypt_password
from backend.models.database import Account
import uuid

router = APIRouter(prefix="/accounts", tags=["accounts"])


class AccountCreate(BaseModel):
    name: str
    platform: str = "juguang"
    client_type: str = "ecommerce"
    username: str
    password: str
    balance_threshold: float = 500.0
    notes: Optional[str] = None
    competitor_keywords: Optional[list] = None
    # 商消
    roi_target: Optional[float] = None
    roi_floor: Optional[float] = None
    # 客资
    cost_per_lead_target: Optional[float] = None
    cost_per_lead_ceiling: Optional[float] = None
    daily_budget: Optional[float] = None
    # 种草
    cpm_target: Optional[float] = None
    cpc_target: Optional[float] = None
    interaction_cost_target: Optional[float] = None


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    balance_threshold: Optional[float] = None
    notes: Optional[str] = None
    competitor_keywords: Optional[list] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None
    roi_target: Optional[float] = None
    roi_floor: Optional[float] = None
    cost_per_lead_target: Optional[float] = None
    cost_per_lead_ceiling: Optional[float] = None
    daily_budget: Optional[float] = None
    cpm_target: Optional[float] = None
    cpc_target: Optional[float] = None
    interaction_cost_target: Optional[float] = None


class AccountOut(BaseModel):
    id: str
    name: str
    platform: str
    client_type: str
    username: str
    balance_threshold: float
    notes: Optional[str]
    roi_target: Optional[float]
    cost_per_lead_target: Optional[float]
    daily_budget: Optional[float]
    cpm_target: Optional[float]
    is_active: bool

    class Config:
        from_attributes = True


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
        client_type=data.client_type,
        username=data.username,
        password=encrypt_password(data.password),
        balance_threshold=data.balance_threshold,
        notes=data.notes,
        competitor_keywords=data.competitor_keywords,
        roi_target=data.roi_target,
        roi_floor=data.roi_floor,
        cost_per_lead_target=data.cost_per_lead_target,
        cost_per_lead_ceiling=data.cost_per_lead_ceiling,
        daily_budget=data.daily_budget,
        cpm_target=data.cpm_target,
        cpc_target=data.cpc_target,
        interaction_cost_target=data.interaction_cost_target,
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
