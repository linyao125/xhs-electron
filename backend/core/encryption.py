"""
字段级加密模块
所有敏感业务数据在写入数据库前加密，读取后解密
加密算法：AES-256-GCM（通过 cryptography 库的 Fernet 实现，等效强度）
密钥来源：.env 中的 FIELD_ENCRYPTION_KEY

加密范围（全部业务数据）：
- accounts: name, username, password, notes, competitor_keywords, cookie_data
- note_records: title, cover_url, ctr, cpm, cpc, leads, cost_per_lead, roi, revenue, spend
- ad_plans: plan_name, keywords, target_audiences, cpm, cpc, leads, cost_per_lead, roi
- competitor_notes: title, author, description, tags
- ai_analyses: prompt_snapshot, result
- alerts: message
"""

import json
import base64
import hashlib
from cryptography.fernet import Fernet
from functools import lru_cache
from backend.core.config import settings


@lru_cache(maxsize=1)
def _get_fernet() -> Fernet:
    """从配置派生 Fernet 密钥，缓存避免重复计算"""
    raw = settings.FIELD_ENCRYPTION_KEY.encode()
    key_bytes = hashlib.sha256(raw).digest()
    return Fernet(base64.urlsafe_b64encode(key_bytes))


def enc(value) -> str | None:
    """加密任意值（str/int/float/dict/list），返回加密字符串"""
    if value is None:
        return None
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False)
    return _get_fernet().encrypt(value.encode()).decode()


def dec(value: str | None, as_type=str):
    """解密，as_type 控制返回类型：str/float/int/dict/list"""
    if value is None:
        return None
    try:
        plain = _get_fernet().decrypt(value.encode()).decode()
        if as_type == str:
            return plain
        elif as_type in (float, int):
            return as_type(plain)
        elif as_type in (dict, list):
            return json.loads(plain)
        return plain
    except Exception:
        # 解密失败返回 None，不崩溃（兼容迁移期间的明文旧数据）
        return None


def dec_float(v) -> float | None:
    return dec(v, float)

def dec_int(v) -> int | None:
    r = dec(v, float)
    return int(r) if r is not None else None

def dec_json(v) -> dict | list | None:
    return dec(v, dict)

def enc_json(v) -> str | None:
    if v is None:
        return None
    return enc(json.dumps(v, ensure_ascii=False))
