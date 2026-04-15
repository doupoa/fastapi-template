"""FastAPI 应用入口"""

import asyncio
import os
from contextlib import asynccontextmanager

import uvicorn
from config import get_settings
from db import close_db_engine, init_db, init_db_engine
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger
from router import admin
from utils.cache import CacheManager

# ==================== 日志配置 ====================


def setup_loguru():
    """配置loguru日志系统"""
    import logging

    if os.getenv("ENVIRONMENT") == "prod":
        logger.remove()
        gunicorn_logger = logging.getLogger("gunicorn.error")
        if gunicorn_logger.handlers:
            logger.add(
                gunicorn_logger.handlers[0],
                level=gunicorn_logger.level,
                enqueue=True,
                backtrace=False,
                diagnose=False,
            )


setup_loguru()

# ==================== 全局配置 ====================

config = get_settings()


# ==================== 应用工厂 ====================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # ---- 启动 ----
    await init_db_engine()
    await init_db()

    cache_manager = CacheManager.get_instance()

    logger.info("应用初始化完成")

    yield

    # ---- 关闭 ----
    await cache_manager.close()
    await close_db_engine()
    logger.info("应用资源清理完成")


def create_app() -> FastAPI:
    """创建 FastAPI 应用实例"""
    settings = get_settings()

    if settings.environment == "prod":
        app = FastAPI(
            docs_url=None,
            redoc_url=None,
            openapi_url=None,
            lifespan=lifespan,
        )
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["https://your-domain.com"],
            allow_credentials=True,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
        )
    else:
        app = FastAPI(lifespan=lifespan)
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # 挂载静态文件
    os.makedirs("static/avatar", exist_ok=True)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    # 注册路由
    app.include_router(admin.router)

    return app


# ==================== 模块级别 app 实例（Gunicorn 使用） ====================

app = create_app()

# ==================== 主程序入口 ====================

if __name__ == "__main__":
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)

# Gunicorn 启动命令:
# gunicorn -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 main:app
