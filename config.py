import os
from functools import lru_cache
from typing import Optional

from dotenv import load_dotenv
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置 - 通过 .env / .env.dev / .env.prod 加载"""

    environment: str = "dev"
    log_level: Optional[str] = "INFO"
    base_url: str = "localhost"

    # ---- MySQL 数据库 ----
    mysql_url: str
    db_echo: Optional[bool] = False
    db_pool_size: Optional[int] = 20
    db_max_overflow: Optional[int] = 30
    db_pool_timeout: Optional[int] = 60
    pool_recycle: Optional[int] = 900

    # ---- Redis ----
    redis_url: str = "redis://localhost:6379/0"
    redis_sock: Optional[str] = None  # 若有，优先用 sock

    # ---- JWT 身份验证 ----
    jwt_secret_key: str = "secret"
    jwt_refresh_secret_key: str = "secret"
    access_token_expire_minutes: Optional[int] = 60
    refresh_token_expire_minutes: Optional[int] = 10080  # 7 天
    algorithm: Optional[str] = "HS256"

    # ---- 静态文件存储路径 ----
    avatar_path: Optional[str] = os.path.join(
        os.path.dirname(__file__), "static", "avatar"
    )

    class Config:
        env_file = [".env"]
        env_file_encoding = "utf-8"


@lru_cache
def get_settings():
    load_dotenv()
    env_file = ".env.dev"
    if os.getenv("ENVIRONMENT") == "prod":
        env_file = ".env.prod"
    return Settings(_env_file=[".env", env_file])
