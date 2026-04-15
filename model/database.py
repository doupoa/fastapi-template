from datetime import datetime

import sqlalchemy
from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase


class Base(AsyncAttrs, DeclarativeBase):
    """SQLAlchemy 异步基类"""
    __table_args__ = {'mysql_engine': 'InnoDB'}
    metadata: sqlalchemy.MetaData = sqlalchemy.MetaData()


class User(Base):
    """用户表 - 管理员和运营人员"""
    __tablename__ = "users"
    __table_args__ = {'mysql_collate': 'utf8mb4_general_ci'}

    id = Column(Integer, primary_key=True, autoincrement=True, comment="自增ID")
    uid = Column(String(36), unique=True, nullable=True, comment="用户ID")
    username = Column(String(36), unique=True, nullable=False, comment="登录用户名")
    password = Column(String(128), nullable=False, comment="密码")
    nickname = Column(String(36), default="用户", comment="账户昵称")
    realname = Column(String(36), comment="真实姓名")
    permission = Column(
        String(16), default="operator",
        nullable=False, comment="用户身份 admin管理员 operator 运营"
    )
    status = Column(Integer, default=0, nullable=True, comment="状态 1正常 0禁用")
