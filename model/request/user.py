from typing import Optional

from pydantic import BaseModel


class UserLogin(BaseModel):
    username: str
    password: str


class RefreshToken(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    uid: Optional[str] = None
    username: Optional[str] = None
    nickname: Optional[str] = None
    realname: Optional[str] = None
    status: Optional[int] = 0
    oldPassword: Optional[str] = None
    newPassword: Optional[str] = None
