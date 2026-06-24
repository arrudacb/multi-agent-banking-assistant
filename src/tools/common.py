import logging

from src.context import agent_name_ctx, thread_id_ctx
from src.db.session import get_db_session
from src.repositories.action_log_repository import ActionLogRepository

logger = logging.getLogger(__name__)


def log_action(
    action_type: str,
    status: str,
    payload: dict | None = None,
    **kwargs,
) -> None:
    try:
        with get_db_session() as session:
            ActionLogRepository(session).log(
                action_type=action_type,
                status=status,
                thread_id=thread_id_ctx.get(),
                agent_name=agent_name_ctx.get(),
                payload=payload,
                **kwargs,
            )
    except Exception:
        logger.exception("Falha ao registrar action_log: %s", action_type)
