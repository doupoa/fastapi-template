"""Token状态管理器 - 实现有状态JWT，支持黑/白名单"""

import json
import time
from typing import Any, Dict, List, Optional

from config import get_settings
from jose import jwt
from jose.exceptions import JWTError
from loguru import logger
from utils.cache import CacheManager

config = get_settings()


class TokenStateManager:
    """管理JWT状态，实现黑名单和白名单机制"""

    def __init__(self):
        self.cache = CacheManager.get_instance()
        self.ACTIVE_TOKEN_PREFIX = "active_token:"
        self.USER_TOKENS_PREFIX = "user_tokens:"
        self.REVOKED_TOKEN_PREFIX = "revoked_token:"

    def _decode_token(self, token: str) -> Optional[Dict]:
        """尝试用 access/refresh 密钥解码 token"""
        payload = None
        for key in [config.jwt_secret_key, config.jwt_refresh_secret_key]:
            try:
                payload = jwt.decode(token, key, algorithms=config.algorithm)
                break
            except JWTError:
                continue
        return payload

    async def store_token(
        self, token: str, user_id: str, device_info: Optional[Dict[str, Any]] = None
    ) -> bool:
        """存储token到白名单（活跃token）"""
        try:
            payload = self._decode_token(token)
            if not payload:
                return False

            jti = payload.get("jti", token)
            exp = payload.get("exp", 0)
            uid = payload.get("sub", user_id)

            current_time = int(time.time())
            if exp <= current_time:
                logger.warning(f"尝试存储已过期的token: {jti}")
                return False

            ttl = exp - current_time
            token_data = {
                "uid": uid,
                "user_id": user_id,
                "exp": exp,
                "device": device_info or {},
                "created_at": current_time,
            }

            async with self.cache.redis_connection() as redis:
                await redis.set(
                    f"{self.ACTIVE_TOKEN_PREFIX}{jti}",
                    json.dumps(token_data),
                    ex=ttl,
                )
                await redis.sadd(f"{self.USER_TOKENS_PREFIX}{uid}", jti)
                await redis.expire(
                    f"{self.USER_TOKENS_PREFIX}{uid}",
                    config.refresh_token_expire_minutes * 60,
                )

            logger.info(f"Token已存储到白名单: jti={jti}, uid={uid}")
            return True

        except Exception as e:
            logger.error(f"存储token到白名单失败: {e}")
            return False

    async def revoke_token(self, token: str, reason: str = "logout") -> bool:
        """撤销token（加入黑名单）"""
        try:
            payload = self._decode_token(token)
            if not payload:
                return False

            jti = payload.get("jti", token)
            uid = payload.get("sub")
            exp = payload.get("exp", 0)

            current_time = int(time.time())
            if exp <= current_time:
                return True

            ttl = exp - current_time

            async with self.cache.redis_connection() as redis:
                await redis.delete(f"{self.ACTIVE_TOKEN_PREFIX}{jti}")
                if uid:
                    await redis.srem(f"{self.USER_TOKENS_PREFIX}{uid}", jti)

                revoked_data = {
                    "reason": reason,
                    "revoked_at": current_time,
                    "original_exp": exp,
                    "uid": uid,
                }
                await redis.set(
                    f"{self.REVOKED_TOKEN_PREFIX}{jti}",
                    json.dumps(revoked_data),
                    ex=ttl,
                )

            logger.info(f"Token已撤销: jti={jti}, reason={reason}")
            return True

        except Exception as e:
            logger.error(f"撤销token失败: {e}")
            return False

    async def is_token_revoked(self, token: str) -> bool:
        """检查token是否被撤销"""
        try:
            payload = self._decode_token(token)
            if not payload:
                return True

            jti = payload.get("jti", token)

            async with self.cache.redis_connection() as redis:
                revoked = await redis.get(f"{self.REVOKED_TOKEN_PREFIX}{jti}")
                if revoked:
                    return True

                active = await redis.get(f"{self.ACTIVE_TOKEN_PREFIX}{jti}")
                if not active:
                    return True

                return False

        except Exception as e:
            logger.error(f"检查token状态失败: {e}")
            return True

    async def revoke_user_tokens(self, uid: str, reason: str = "security") -> int:
        """撤销用户的所有活跃token"""
        try:
            count = 0
            async with self.cache.redis_connection() as redis:
                jti_list = await redis.smembers(f"{self.USER_TOKENS_PREFIX}{uid}")

                if not jti_list:
                    return 0

                for jti in jti_list:
                    jti_str = jti if isinstance(
                        jti, str) else jti.decode("utf-8")
                    token_data = await redis.get(f"{self.ACTIVE_TOKEN_PREFIX}{jti_str}")

                    if token_data:
                        data = json.loads(token_data)
                        exp = data.get("exp", 0)
                        ttl = max(0, exp - int(time.time()))
                        revoked_data = {
                            "reason": reason,
                            "revoked_at": int(time.time()),
                            "original_exp": exp,
                            "uid": uid,
                        }
                        await redis.set(
                            f"{self.REVOKED_TOKEN_PREFIX}{jti_str}",
                            json.dumps(revoked_data),
                            ex=ttl,
                        )

                    await redis.delete(f"{self.ACTIVE_TOKEN_PREFIX}{jti_str}")
                    count += 1

                await redis.delete(f"{self.USER_TOKENS_PREFIX}{uid}")

            logger.info(f"已撤销用户的所有token: uid={uid}, count={count}")
            return count

        except Exception as e:
            logger.error(f"撤销用户所有token失败: {e}")
            return 0

    async def cleanup_user_tokens(
        self, uid: str, except_jti: Optional[str] = None
    ) -> int:
        """清理用户的无效token"""
        try:
            cleaned_count = 0
            current_time = int(time.time())

            async with self.cache.redis_connection() as redis:
                jti_list = await redis.smembers(f"{self.USER_TOKENS_PREFIX}{uid}")

                if not jti_list:
                    return 0

                for jti in jti_list:
                    jti_str = jti if isinstance(
                        jti, str) else jti.decode("utf-8")

                    if except_jti and jti_str == except_jti:
                        continue

                    token_data = await redis.get(f"{self.ACTIVE_TOKEN_PREFIX}{jti_str}")

                    if not token_data:
                        await redis.srem(f"{self.USER_TOKENS_PREFIX}{uid}", jti_str)
                        cleaned_count += 1
                        continue

                    data = json.loads(token_data)
                    exp = data.get("exp", 0)
                    if exp <= current_time:
                        await redis.srem(f"{self.USER_TOKENS_PREFIX}{uid}", jti_str)
                        cleaned_count += 1

            if cleaned_count > 0:
                logger.info(f"清理用户无效token: uid={uid}, count={cleaned_count}")

            return cleaned_count

        except Exception as e:
            logger.error(f"清理用户无效token失败: {e}")
            return 0


# ========== 全局单例 ==========

_token_manager_instance = None


def get_token_manager() -> TokenStateManager:
    global _token_manager_instance
    if _token_manager_instance is None:
        _token_manager_instance = TokenStateManager()
    return _token_manager_instance
