"""JWT认证 & 密码加解密"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from config import get_settings
from fastapi.security import OAuth2PasswordBearer
from jose import jwt
from loguru import logger
from model.database import User

config = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/user/login")

if config.jwt_secret_key == "secret" or config.jwt_refresh_secret_key == "secret":
    logger.warning(
        "即将使用默认JWT密钥，请及时前往 .env 文件增改 JWT_SECRET_KEY 及 JWT_REFRESH_SECRET_KEY 字段"
    )


# ========== 密码哈希 ==========

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def check_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))


# ========== JWT Token ==========

class JWTAuth:
    def create_token(
        self,
        subject: User,
        expires_delta: Optional[int],
        token_type: str = "access",
    ) -> str:
        """
        通用 JWT token 创建

        :param subject: token 主体（User 对象）
        :param expires_delta: 过期时间（分钟）
        :param token_type: "access" 或 "refresh"
        """
        if expires_delta is not None:
            expires_delta = datetime.now(
                timezone.utc) + timedelta(minutes=expires_delta)
        else:
            if token_type == "access":
                expires_delta = datetime.now(timezone.utc) + timedelta(
                    minutes=config.access_token_expire_minutes
                )
            else:
                expires_delta = datetime.now(timezone.utc) + timedelta(
                    minutes=config.refresh_token_expire_minutes
                )

        jti = str(uuid.uuid4())

        to_encode = {
            "exp": expires_delta,
            "sub": subject.uid,
            "nic": subject.nickname,
            "per": subject.permission,
            "jti": jti,
        }

        secret_key = (
            config.jwt_secret_key if token_type == "access" else config.jwt_refresh_secret_key
        )
        return jwt.encode(to_encode, secret_key, config.algorithm)

    def create_access_token(self, subject: User, expires_delta=None) -> str:
        return self.create_token(subject, expires_delta, "access")

    def create_refresh_token(self, subject: User, expires_delta=None) -> str:
        return self.create_token(subject, expires_delta, "refresh")
