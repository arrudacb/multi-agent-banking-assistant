from sqlalchemy.orm import Session

from src.db.models import ActionLog


class ActionLogRepository:
    def __init__(self, session: Session):
        self._session = session

    def log(
        self,
        action_type: str,
        status: str,
        *,
        thread_id: str | None = None,
        cpf_cliente: str | None = None,
        agent_name: str | None = None,
        payload: dict | None = None,
        error_type: str | None = None,
        error_message: str | None = None,
    ) -> ActionLog:
        entry = ActionLog(
            thread_id=thread_id,
            cpf_cliente=cpf_cliente,
            agent_name=agent_name,
            action_type=action_type,
            payload=payload,
            status=status,
            error_type=error_type,
            error_message=error_message,
        )
        self._session.add(entry)
        self._session.flush()
        return entry
