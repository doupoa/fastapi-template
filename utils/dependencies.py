"""FastAPI 依赖项 - 用户认证与信息获取"""

import time
from typing import Optional, Union

from config import get_settings
from db.selects.user import get_user_info
from fastapi import Depends, Request
from jose import ExpiredSignatureError, JWTError, jwt
from loguru import logger
from model.response import Response, UserInfo
from utils.cache import CacheManager
from utils.token_manager import get_token_manager

config = get_settings()
cache = CacheManager.get_instance()
token_manager = get_token_manager()


async def check_token(token: str):
    """验证token并获取用户信息"""
    if token is None:
        return Response(code=10002, message="未提供认证令牌，请重新登录")

    try:
        payload = jwt.decode(token, config.jwt_secret_key, config.algorithm)
        uid: str = payload.get("sub")
        exp: int = payload.get("exp")
        if uid is None:
            return Response(code=10002, message="无效的令牌，请重新登录")
    except (JWTError, ExpiredSignatureError) as e:
        logger.warning(f"Token验证失败: {e}")
        return Response(code=10002, message="令牌无效或已过期，请重新登录")

    user = await get_user_info(uid)
    if user is None:
        return Response(code=10002, message="用户不存在")

    if user.status != 1:
        if user.permission == "admin":
            logger.warning("管理员账户状态被设为禁用，已强制登录，请及时处理！")
            return UserInfo(
                id=user.id, uid=user.uid, username=user.username,
                realname=user.realname, nickname=user.nickname,
                permission=user.permission, expired=exp,
            )
        return Response(code=10007, message="账户被禁用")

    return UserInfo(
        id=user.id, uid=user.uid, username=user.username,
        realname=user.realname, nickname=user.nickname,
        permission=user.permission, expired=exp,
    )


async def get_token_from_cookie(request: Request) -> Optional[str]:
    """从Cookie中获取access_token"""
    return request.cookies.get("access_token")


async def get_current_user(
    token: Optional[str] = Depends(get_token_from_cookie),
    request: Request = None,
):
    """
    从Cookie中获取token并验证，返回当前用户信息
    支持从Cookie和Authorization头两种方式获取token
    """
    if not token and request:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

    if not token:
        return Response(code=10002, message="登录态已过期（未提供认证令牌），请重新登录")

    # 黑名单检查
    if await token_manager.is_token_revoked(token):
        logger.warning(f"尝试使用已撤销的token: {token[:20]}...")
        return Response(code=10002, message="登录态已过期（令牌失效），请重新登录")

    # Redis缓存检查
    async with cache.redis_connection() as redis:
        cache_info = await redis.get("user:" + token)
        if cache_info:
            return UserInfo.model_validate_json(cache_info)

    # 验证token并获取用户信息
    info = await check_token(token)
    if isinstance(info, Response):
        return info

    # 存储到缓存
    async with cache.redis_connection() as redis:
        ttl = int(info.expired - time.time())
        if ttl > 0:
            await redis.set("user:" + token, info.model_dump_json(), ex=ttl)

    return info
