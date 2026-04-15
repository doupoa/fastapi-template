"""数据库模块 - 异步SQLAlchemy引擎与会话管理"""

from config import get_settings
from loguru import logger
from model.database import Base, User
from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import (AsyncEngine, AsyncSession,
                                    async_sessionmaker, create_async_engine)
from utils.crypt import hash_password
from utils.generate import generate_password, generate_user_id

config = get_settings()

# 全局引擎和会话工厂
async_engine: AsyncEngine | None = None
async_session: async_sessionmaker | None = None


async def create_db_engine() -> AsyncEngine:
    """创建数据库引擎"""
    engine = create_async_engine(
        config.mysql_url,
        echo=config.db_echo,
        pool_size=config.db_pool_size,
        pool_timeout=config.db_pool_timeout,
        pool_recycle=config.pool_recycle,
        max_overflow=config.db_max_overflow,
    )
    return engine


async def init_db_engine():
    """初始化数据库引擎"""
    global async_engine
    if async_engine is None:
        async_engine = await create_db_engine()
    return async_engine


async def init_async_session():
    """初始化异步会话工厂"""
    global async_session
    engine = await init_db_engine()
    if async_session is None:
        async_session = async_sessionmaker(
            engine, expire_on_commit=False, class_=AsyncSession
        )
    return async_session


async def get_db():
    """FastAPI 依赖项：获取数据库会话"""
    session = await init_async_session()
    async with session() as session_instance:
        yield session_instance


async def init_db():
    """初始化数据库：创建所有表 + 创建默认管理员"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # 检查是否存在管理员账户
        user = (
            await conn.execute(select(User).where(User.permission == "admin"))
        ).scalars().all()

        if not user:
            pwd = generate_password()
            await conn.execute(
                insert(User).values(
                    username="admin",
                    password=hash_password(pwd),
                    nickname="管理员",
                    permission="admin",
                    uid=generate_user_id(),
                    status=1,
                )
            )
            logger.warning(
                f"管理员列表为空，已创建初始管理员账户。账号: admin，密码: {pwd}"
            )
        await conn.commit()


async def close_db_engine():
    """关闭数据库引擎"""
    global async_engine
    if async_engine:
        await async_engine.dispose()
        async_engine = None
