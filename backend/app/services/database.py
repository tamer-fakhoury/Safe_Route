from functools import lru_cache
import asyncpg
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()

_pool: asyncpg.Pool | None = None


async def init_pool():
    global _pool
    try:
        _pool = await asyncpg.create_pool(
            settings.database_url.replace("+asyncpg", ""),
            min_size=1,
            max_size=5,
        )
        await logger.info("db_pool_initialized")
        return _pool
    except Exception as e:
        await logger.error("db_pool_init_failed", error=str(e))
        raise


async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


async def get_pool() -> asyncpg.Pool:
    if _pool is None:
        try:
            return await init_pool()
        except Exception as e:
            raise ConnectionError(f"Database unavailable: {e}")
    return _pool
