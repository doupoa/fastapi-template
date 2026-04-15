"""封装常用用户查询方法"""

from db import init_async_session
from model.database import User
from sqlalchemy import exists, or_, select


async def get_user_info(uid: str = None, id: str = None):
    """根据 uid 或 id 获取用户信息"""
    if uid == id == None:
        return None
    session_maker = await init_async_session()
    async with session_maker() as session:
        return (
            await session.execute(
                select(User).where(or_(User.uid == uid, User.id == id))
            )
        ).scalar_one_or_none()


async def check_username(username: str):
    """检查用户名是否已存在"""
    session_maker = await init_async_session()
    async with session_maker() as session:
        return (
            await session.execute(select(exists().where(User.username == username)))
        ).scalar()
