"""通用生成工具 - 用户ID、随机密码等"""

import secrets
import string
import uuid


def generate_user_id() -> str:
    """生成唯一用户ID（32位hex）"""
    return uuid.uuid4().hex


def generate_password(length: int = 12) -> str:
    """生成随机密码（包含字母、数字和标点）"""
    chars = string.ascii_letters + string.digits + string.punctuation
    return "".join(secrets.choice(chars) for _ in range(length))
