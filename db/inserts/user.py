"""封装常用用户插入方法"""

from db import init_async_session
from model.database import User
from sqlalchemy import insert


async def insert_user(user: User):
    """插入新用户"""
    session_maker = await init_async_session()
    async with session_maker() as session:
        result = await session.execute(
            insert(User).values(
                uid=user.uid,
                username=user.username,
                password=user.password,
                nickname=user.nickname,
                realname=user.realname,
                permission=user.permission or "operator",
                status=user.status,
            )
        )
        await session.commit()
        return result.inserted_primary_key[0]
