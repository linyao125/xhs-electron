from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text, DateTime, ForeignKey, JSON
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

Base = declarative_base()


def gen_uuid():
    return str(uuid.uuid4())


class Account(Base):
    """
    投流账户配置
    client_type 三种类型决定完全不同的分析逻辑：
      ecommerce = 商消（ROI为核，笔记质量→计划跑量，消耗越高越好）
      lead      = 客资（开口成本+精准度，日预算固定，私信量越多越好）
      seeding   = 种草（CPM/CPC/互动成本，出价调优+周期复盘）
    """
    __tablename__ = "accounts"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String(100), nullable=False, comment="账户名称/客户备注")
    platform = Column(String(20), default="juguang", comment="juguang=聚光 pugongying=蒲公英")
    client_type = Column(String(20), default="ecommerce",
                         comment="ecommerce | lead | seeding")

    username = Column(String(100), nullable=False, comment="登录账号")
    password = Column(String(255), nullable=False, comment="登录密码(Fernet加密)")

    # 通用
    balance_threshold = Column(Float, default=500.0, comment="余额警戒线(元)，低于此值自动截屏+弹窗")
    notes = Column(Text, nullable=True,
                   comment="账户背景：品类、客单价、目标人群画像、特殊注意事项，作为AI分析上下文")
    competitor_keywords = Column(JSON, nullable=True,
                                 comment="竞品搜索关键词列表，如['家居装修','软装设计']")

    # 商消专属
    roi_target = Column(Float, nullable=True, comment="[商消] ROI目标值")
    roi_floor = Column(Float, nullable=True, comment="[商消] ROI最低容忍线，持续低于建议暂停")

    # 客资专属
    cost_per_lead_target = Column(Float, nullable=True, comment="[客资] 开口成本目标(元)")
    cost_per_lead_ceiling = Column(Float, nullable=True, comment="[客资] 开口成本上限，超过告警")
    daily_budget = Column(Float, nullable=True, comment="[客资] 日预算(元)")

    # 种草专属
    cpm_target = Column(Float, nullable=True, comment="[种草] CPM目标(元/千次)")
    cpc_target = Column(Float, nullable=True, comment="[种草] CPC目标(元)")
    interaction_cost_target = Column(Float, nullable=True, comment="[种草] 互动成本目标(元)")
    campaign_start = Column(DateTime, nullable=True, comment="[种草] 本轮投放开始时间")
    campaign_end = Column(DateTime, nullable=True, comment="[种草] 本轮投放结束时间")

    is_active = Column(Boolean, default=True)
    cookie_data = Column(Text, nullable=True, comment="Cookie缓存(JSON字符串)")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    balance_records = relationship("BalanceRecord", back_populates="account", cascade="all, delete-orphan")
    note_records = relationship("NoteRecord", back_populates="account", cascade="all, delete-orphan")
    plans = relationship("AdPlan", back_populates="account", cascade="all, delete-orphan")
    analyses = relationship("AIAnalysis", back_populates="account", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="account", cascade="all, delete-orphan")
    screenshots = relationship("Screenshot", back_populates="account", cascade="all, delete-orphan")


class BalanceRecord(Base):
    __tablename__ = "balance_records"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    balance = Column(Float, nullable=False)
    daily_cost = Column(Float, nullable=True)
    recorded_at = Column(DateTime, server_default=func.now())

    account = relationship("Account", back_populates="balance_records")


class NoteRecord(Base):
    __tablename__ = "note_records"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    note_id = Column(String(100))
    title = Column(String(500))
    cover_url = Column(String(1000))
    note_type = Column(String(20), comment="image/video")

    # 互动数据
    likes = Column(Integer, default=0)
    collects = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    views = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    interaction_count = Column(Integer, default=0)

    # 投放指标
    ctr = Column(Float, nullable=True)
    cpm = Column(Float, nullable=True)
    cpc = Column(Float, nullable=True)
    interaction_cost = Column(Float, nullable=True)

    # 商消
    orders = Column(Integer, default=0)
    revenue = Column(Float, default=0)
    roi = Column(Float, nullable=True)

    # 客资
    leads = Column(Integer, default=0)
    cost_per_lead = Column(Float, nullable=True)

    spend = Column(Float, default=0)
    status = Column(String(20))
    raw_data = Column(JSON)
    scraped_at = Column(DateTime, server_default=func.now())

    account = relationship("Account", back_populates="note_records")


class AdPlan(Base):
    __tablename__ = "ad_plans"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    plan_id = Column(String(100))
    plan_name = Column(String(500))
    status = Column(String(20))
    budget = Column(Float)
    spend = Column(Float, default=0)
    target_audiences = Column(JSON)
    keywords = Column(JSON)
    negative_keywords = Column(JSON)
    bid_type = Column(String(50))
    bid_price = Column(Float)

    # 指标
    views = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    ctr = Column(Float, nullable=True)
    cpm = Column(Float, nullable=True)
    cpc = Column(Float, nullable=True)
    interaction_count = Column(Integer, default=0)
    interaction_cost = Column(Float, nullable=True)
    roi = Column(Float, nullable=True)
    revenue = Column(Float, nullable=True)
    leads = Column(Integer, default=0)
    cost_per_lead = Column(Float, nullable=True)

    raw_data = Column(JSON)
    scraped_at = Column(DateTime, server_default=func.now())

    account = relationship("Account", back_populates="plans")


class CompetitorNote(Base):
    """竞品笔记（关键词搜索抓取）"""
    __tablename__ = "competitor_notes"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=True,
                        comment="关联投流账户，用于区分哪个客户的竞品分析")
    keyword = Column(String(200))
    note_id = Column(String(100))
    title = Column(String(500))
    cover_url = Column(String(1000))
    note_type = Column(String(20))
    author = Column(String(200))
    author_id = Column(String(100))
    likes = Column(Integer, default=0)
    collects = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    tags = Column(JSON)
    description = Column(Text, comment="笔记正文")
    rank_position = Column(Integer, nullable=True, comment="搜索排名位置")
    is_promoted = Column(Boolean, default=False, comment="是否推广笔记")
    raw_data = Column(JSON)
    scraped_at = Column(DateTime, server_default=func.now())


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    analysis_type = Column(String(80), comment=(
        "ecommerce_note_vs_competitor | ecommerce_note_optimize | "
        "lead_note_optimize | lead_keyword_audience | lead_plan_optimize | "
        "seeding_bid_advice | seeding_campaign_review"
    ))
    target_id = Column(String, nullable=True)
    prompt_snapshot = Column(Text)
    result = Column(Text)
    model_used = Column(String(50), default="gemma4")
    status = Column(String(20), default="pending", comment="pending/done/failed")
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)

    account = relationship("Account", back_populates="analyses")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    alert_type = Column(String(50), comment=(
        "low_balance | low_roi | high_lead_cost | high_cpm"
    ))
    message = Column(Text)
    current_value = Column(Float)
    threshold_value = Column(Float)
    screenshot_id = Column(String, ForeignKey("screenshots.id"), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())

    account = relationship("Account", back_populates="alerts")
    screenshot = relationship("Screenshot")


class Screenshot(Base):
    """截屏记录"""
    __tablename__ = "screenshots"

    id = Column(String, primary_key=True, default=gen_uuid)
    account_id = Column(String, ForeignKey("accounts.id"), nullable=False)
    trigger = Column(String(50), comment="balance_alert=余额告警触发 | manual=手动截屏")
    file_path = Column(String(500))
    file_name = Column(String(200))
    page_url = Column(String(500))
    description = Column(String(200), comment="如：余额¥320低于警戒线¥500")
    created_at = Column(DateTime, server_default=func.now())

    account = relationship("Account", back_populates="screenshots")
