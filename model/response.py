from typing import Any, Optional

from pydantic import BaseModel, model_validator

# ============================================
# 统一错误码映射
# ============================================
code_map = {
    -1: "未知错误",
    0: "请求成功",
    10001: "用户名或密码错误",
    10002: "身份凭证失效，请重新登录(AT)",
    10003: "身份凭证失效，请重新登录(RT)",
    10004: "字段长度超过阈值",
    10005: "名称已存在",
    10006: "缺少关键字段",
    10007: "账户被禁用",
    10008: "账户无权限",
    10009: "操作无效",
    10010: "数据错误",
}


class Response(BaseModel):
    """统一响应模型

    ## code 说明
    - 0: 请求成功
    - -1: 未知错误
    - 10001: 用户名或密码错误
    - 10002: 身份凭证失效 (AT)
    - 10003: 身份凭证失效 (RT)
    - 10004~10010: 业务错误
    """
    code: int = 0
    message: str = ""
    data: Any = {}

    @model_validator(mode="after")
    def set_message_from_code(self):
        """code 修改时自动映射到 message"""
        if self.message == "" and self.code in code_map:
            self.message = code_map[self.code]
        return self


class LoginInfo(BaseModel):
    """登录信息模型"""
    token: Optional[str] = ""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    @model_validator(mode="after")
    def set_token_from_access_token(self):
        self.token = self.access_token
        return self


class UserInfo(BaseModel):
    """用户信息模型"""
    id: int
    uid: str = ""
    username: Optional[str] = None
    nickname: Optional[str] = None
    realname: Optional[str] = None
    status: int = 1
    permission: str
    expired: Optional[int] = None
