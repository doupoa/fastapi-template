"""封装常用用户更新方法"""

from db import init_async_session
from model.database import User
from sqlalchemy import update


async def update_user_info(item: User):
    """更新用户基本信息"""
    data = {}
    if item.nickname is not None:
        data["nickname"] = item.nickname
    if item.realname is not None:
        data["realname"] = item.realname
    if item.username is not None:
        data["username"] = item.username
    if item.status is not None:
        data["status"] = item.status

    if data:
        session_maker = await init_async_session()
        async with session_maker() as session:
            await session.execute(
                update(User).where(User.uid == item.uid).values(data)
            )
            await session.commit()


async def update_user_password(item: User):
    """更新用户密码"""
    session_maker = await init_async_session()
    async with session_maker() as session:
        await session.execute(
            update(User).where(User.uid == item.uid).values(
                password=item.password)
        )
        await session.commit()
