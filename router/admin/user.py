"""用户管理路由 - 示例接口（登录 / 用户信息 / Token刷新）"""

from typing import Union

from db.selects.user import get_user_info
from fastapi import APIRouter, Depends, Request
from fastapi import Response as FastAPIResponse
from loguru import logger
from model.database import User
from model.request.user import RefreshToken, UserLogin
from model.response import LoginInfo, Response, UserInfo
from utils.crypt import JWTAuth, check_password
from utils.dependencies import get_current_user
from utils.token_manager import get_token_manager

router = APIRouter(prefix="/user", tags=["用户管理"])
jwt_auth = JWTAuth()
token_manager = get_token_manager()


# ===================== 示例接口 1: 用户登录 =====================

@router.post("/login", response_model=Response)
async def user_login(request: UserLogin):
    """
    示例接口 ① - 用户登录

    - 验证用户名密码
    - 生成 access_token / refresh_token
    - 将 token 存入 Redis 白名单
    """
    user = await get_user_info(id=request.username)
    if user is None:
        return Response(code=10001)

    if not check_password(request.password, user.password):
        return Response(code=10001)

    if user.status != 1:
        return Response(code=10007)

    # 生成 token
    access_token = jwt_auth.create_access_token(user)
    refresh_token = jwt_auth.create_refresh_token(user)

    # 存储到 Redis 白名单
    await token_manager.store_token(access_token, str(user.id))
    await token_manager.store_token(refresh_token, str(user.id))

    login_info = LoginInfo(
        access_token=access_token,
        refresh_token=refresh_token,
    )

    resp = FastAPIResponse(
        content=Response(
            data=login_info.model_dump(),
        ).model_dump_json(),
        media_type="application/json",
    )
    resp.set_cookie("access_token", access_token,
                    httponly=True, max_age=60 * 60)
    resp.set_cookie("refresh_token", refresh_token,
                    httponly=True, max_age=60 * 60 * 24 * 7)
    return resp


# ===================== 示例接口 2: 获取当前用户信息 =====================

@router.get("/info", response_model=Response)
async def user_info(user: Union[UserInfo, Response] = Depends(get_current_user)):
    """
    示例接口 ② - 获取当前登录用户信息

    - 通过 Cookie / Authorization 头携带 token
    - 依赖项 get_current_user 自动完成验证
    """
    if isinstance(user, Response):
        return user
    return Response(data=user.model_dump())


# ===================== 示例接口 3: 刷新 Token =====================

@router.post("/refresh", response_model=Response)
async def refresh_token(request: RefreshToken):
    """
    示例接口 ③ - 刷新访问令牌

    - 使用 refresh_token 换取新的 access_token
    """
    from config import get_settings
    from jose import ExpiredSignatureError, JWTError, jwt

    config = get_settings()

    try:
        payload = jwt.decode(
            request.refresh_token, config.jwt_refresh_secret_key, config.algorithm
        )
        uid = payload.get("sub")
        if uid is None:
            return Response(code=10003)
    except (JWTError, ExpiredSignatureError):
        return Response(code=10003)

    # 检查 refresh_token 是否被撤销
    if await token_manager.is_token_revoked(request.refresh_token):
        return Response(code=10003)

    user = await get_user_info(uid)
    if user is None:
        return Response(code=10003)

    # 撤销旧的 refresh_token
    await token_manager.revoke_token(request.refresh_token, reason="refresh")

    # 生成新的 token
    new_access = jwt_auth.create_access_token(user)
    new_refresh = jwt_auth.create_refresh_token(user)

    # 存储新 token
    await token_manager.store_token(new_access, str(user.id))
    await token_manager.store_token(new_refresh, str(user.id))

    login_info = LoginInfo(
        access_token=new_access,
        refresh_token=new_refresh,
    )

    resp = FastAPIResponse(
        content=Response(data=login_info.model_dump()).model_dump_json(),
        media_type="application/json",
    )
    resp.set_cookie("access_token", new_access, httponly=True, max_age=60 * 60)
    resp.set_cookie("refresh_token", new_refresh,
                    httponly=True, max_age=60 * 60 * 24 * 7)
    return resp
