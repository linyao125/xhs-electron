from cryptography.fernet import Fernet
from backend.core.config import settings
import base64
import hashlib


def _get_fernet() -> Fernet:
    # 从 ENCRYPTION_KEY 派生 32 字节 Fernet key
    key_bytes = hashlib.sha256(settings.ENCRYPTION_KEY.encode()).digest()
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


def encrypt_password(plain: str) -> str:
    f = _get_fernet()
    return f.encrypt(plain.encode()).decode()


def decrypt_password(encrypted: str) -> str:
    f = _get_fernet()
    return f.decrypt(encrypted.encode()).decode()
