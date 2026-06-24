import contextvars

thread_id_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar("thread_id", default=None)
agent_name_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar("agent_name", default=None)
