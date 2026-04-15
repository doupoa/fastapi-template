from fastapi import APIRouter
from router.admin.user import router as user_router

router = APIRouter(prefix="/admin", tags=["管理端接口"])

router.include_router(user_router)
