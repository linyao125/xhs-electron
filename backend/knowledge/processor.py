"""
知识库处理器
视频：用 faster-whisper 转文字（本地跑，不联网）
PDF：用 pdfplumber 提取文字
然后切片 → AI提取关键词 → 加密存库
"""
import asyncio
import uuid
import json
import re
from datetime import datetime
from pathlib import Path

CHUNK_SIZE = 600   # 每个片段约600字
CHUNK_OVERLAP = 100  # 片段间重叠100字，保证上下文连贯


async def process_video(file_path: str, doc_id: str, category: str) -> str:
    """
    MP4 → 转录文字 → 切片 → 存库
    使用 faster-whisper（比 openai-whisper 快3-5倍，支持CPU）
    """
    loop = asyncio.get_event_loop()
    text = await loop.run_in_executor(None, _transcribe_video, file_path)
    return text


def _transcribe_video(file_path: str) -> str:
    """同步转录（在线程池中运行）"""
    try:
        from faster_whisper import WhisperModel
        # tiny 模型只需 ~150MB内存，适合4GB服务器
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, info = model.transcribe(file_path, language="zh")
        text = " ".join([seg.text for seg in segments])
        return text
    except ImportError:
        raise RuntimeError("请先安装 faster-whisper: pip install faster-whisper")


async def process_pdf(file_path: str) -> str:
    """PDF → 提取文字"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _extract_pdf, file_path)


def _extract_pdf(file_path: str) -> str:
    try:
        import pdfplumber
        texts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    texts.append(t)
        return "\n".join(texts)
    except ImportError:
        raise RuntimeError("请先安装 pdfplumber: pip install pdfplumber")


def split_into_chunks(text: str) -> list[dict]:
    """
    将长文本切分为重叠片段
    返回 [{"index": 0, "content": "...", "keywords": [...]}]
    """
    # 按句子边界切分
    sentences = re.split(r'(?<=[。！？\n])', text)
    chunks = []
    current = []
    current_len = 0

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        current.append(sent)
        current_len += len(sent)

        if current_len >= CHUNK_SIZE:
            chunk_text = "".join(current)
            chunks.append({
                "index": len(chunks),
                "content": chunk_text,
                "keywords": extract_keywords(chunk_text),
            })
            # 保留最后 CHUNK_OVERLAP 字作为下一片段的开头
            overlap_text = chunk_text[-CHUNK_OVERLAP:]
            current = [overlap_text]
            current_len = len(overlap_text)

    if current:
        chunk_text = "".join(current)
        if chunk_text.strip():
            chunks.append({
                "index": len(chunks),
                "content": chunk_text,
                "keywords": extract_keywords(chunk_text),
            })

    return chunks


def extract_keywords(text: str) -> list[str]:
    """
    简单关键词提取（基于规则，不依赖额外模型）
    提取投流领域的高频专业词汇
    """
    # 投流领域关键词词典
    domain_keywords = [
        # 出价相关
        "ocpm", "ocpc", "cpm", "cpc", "roi", "出价", "竞价", "智能出价", "手动出价",
        "学习期", "冷启动", "起量", "跑量", "限速",
        # 人群相关
        "定向", "人群", "兴趣标签", "行为标签", "dmp", "lookalike", "相似人群",
        "排除人群", "自定义人群", "系统推荐人群",
        # 笔记相关
        "封面", "标题", "钩子", "ctr", "点击率", "转化率", "留资", "私信", "开口",
        "种草", "爆文", "素材", "视频", "图文", "笔记质量",
        # 计划结构
        "计划", "广告组", "创意", "预算", "日预算", "总预算", "投放时段",
        # 效果指标
        "转化成本", "客资成本", "互动成本", "曝光量", "展现量", "点击量",
        # 平台特有
        "聚光", "蒲公英", "搜索", "信息流", "发现页", "搜索词", "关键词",
    ]

    found = []
    text_lower = text.lower()
    for kw in domain_keywords:
        if kw in text_lower:
            found.append(kw)

    return found[:20]  # 最多返回20个关键词


def search_knowledge(query: str, chunks: list[dict], top_k: int = 5) -> list[dict]:
    """
    基于关键词的简单检索（替代向量检索）
    计算 query 关键词和 chunk 关键词的交集数量，取 top_k
    """
    query_keywords = set(extract_keywords(query))
    query_words = set(query.split())

    scored = []
    for chunk in chunks:
        chunk_keywords = set(chunk.get("keywords") or [])
        # 专业词匹配分
        kw_score = len(query_keywords & chunk_keywords) * 3
        # 原文词匹配分
        content = chunk.get("content", "")
        word_score = sum(1 for w in query_words if len(w) > 1 and w in content)
        total_score = kw_score + word_score

        if total_score > 0:
            scored.append({"score": total_score, "chunk": chunk})

    scored.sort(key=lambda x: x["score"], reverse=True)
    return [item["chunk"] for item in scored[:top_k]]
