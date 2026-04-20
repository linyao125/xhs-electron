from sqlalchemy import Column, String, Text, DateTime, JSON, Integer
from sqlalchemy.sql import func
from backend.models.database import Base
import uuid


class KnowledgeDoc(Base):
    """知识文档（一个视频/一份PDF = 一条记录）"""
    __tablename__ = "knowledge_docs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(500), comment="文档标题（加密）")
    source_type = Column(String(20), comment="video/pdf/text")
    source_file = Column(String(500), comment="原始文件路径")
    category = Column(String(50), comment=(
        "bid_strategy | note_creation | audience | "
        "competitor | review | platform | general"
    ))
    summary = Column(Text, comment="AI生成的内容摘要（加密）")
    full_text = Column(Text, comment="全文内容（加密）")
    chunk_count = Column(Integer, default=0)
    status = Column(String(20), default="pending",
                    comment="pending/processing/done/failed")
    created_at = Column(DateTime, server_default=func.now())
    processed_at = Column(DateTime, nullable=True)


class KnowledgeChunk(Base):
    """知识片段（切分后的小块，关键词检索）"""
    __tablename__ = "knowledge_chunks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    doc_id = Column(String, nullable=False)
    chunk_index = Column(Integer)
    content = Column(Text, comment="片段内容（加密）")
    keywords = Column(JSON, comment="关键词列表，用于匹配检索")
    category = Column(String(50))
    created_at = Column(DateTime, server_default=func.now())


class LearningNote(Base):
    """学习笔记（AI发现的知识盲点）"""
    __tablename__ = "learning_notes"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    topic = Column(String(200), comment="知识点主题（加密）")
    content = Column(Text, comment="学习内容（加密）")
    source = Column(String(100), comment="analysis=分析中发现 | manual=手动添加")
    related_account = Column(String, nullable=True)
    is_mastered = Column(Integer, default=0, comment="0=未掌握 1=学习中 2=已掌握")
    created_at = Column(DateTime, server_default=func.now())
