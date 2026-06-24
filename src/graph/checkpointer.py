import logging

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.redis import RedisSaver

from src.config.settings import get_settings

logger = logging.getLogger(__name__)

_checkpointer: RedisSaver | MemorySaver | None = None


def get_checkpointer() -> RedisSaver | MemorySaver:
    global _checkpointer
    if _checkpointer is None:
        settings = get_settings()
        ttl = {
            "default_ttl": settings.redis_ttl_seconds,
            "refresh_on_read": True,
        }
        try:
            checkpointer = RedisSaver(redis_url=settings.redis_url, ttl=ttl)
            checkpointer.setup()
            _checkpointer = checkpointer
            logger.info("Redis checkpointer inicializado.")
        except Exception as exc:
            logger.warning(
                "Redis checkpointer indisponível (%s). Usando memória local.", exc
            )
            _checkpointer = MemorySaver()
    return _checkpointer


def check_redis_connection() -> bool:
    try:
        cp = get_checkpointer()
        return isinstance(cp, RedisSaver)
    except Exception as exc:
        logger.warning("Redis indisponível: %s", exc)
        return False
