from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI

from src.config.settings import get_settings


@lru_cache
def get_chat_model() -> BaseChatModel:
    settings = get_settings()
    if not settings.openai_api_key:
        raise ValueError(
            "OPENAI_API_KEY não configurada. Defina a chave no .env "
            "(API compatível com OpenAI, ex.: DeepSeek em https://api.deepseek.com/v1)."
        )

    kwargs: dict = {
        "model": settings.openai_model,
        "temperature": settings.openai_temperature,
        "api_key": settings.openai_api_key,
    }
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url

    return ChatOpenAI(**kwargs)
