from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4.1-mini")
    openai_base_url: str | None = Field(default=None)
    openai_temperature: float = Field(default=0.3)

    @field_validator("openai_base_url", mode="before")
    @classmethod
    def empty_base_url_to_none(cls, value: str | None) -> str | None:
        if value == "" or value is None:
            return None
        return value

    database_url: str = Field(
        default="postgresql+psycopg://banco:banco@localhost:5432/banco_agil"
    )
    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_ttl_seconds: int = Field(default=86400)

    frankfurter_base_url: str = Field(default="https://api.frankfurter.app")

    peso_renda: float = Field(default=30.0)
    peso_emprego_formal: float = Field(default=300.0)
    peso_emprego_autonomo: float = Field(default=200.0)
    peso_emprego_desempregado: float = Field(default=0.0)
    peso_dependentes: dict[int, float] = Field(
        default_factory=lambda: {0: 100.0, 1: 80.0, 2: 60.0, 3: 30.0}
    )
    peso_dividas_sim: float = Field(default=-100.0)
    peso_dividas_nao: float = Field(default=100.0)

    max_auth_attempts: int = Field(default=3)


@lru_cache
def get_settings() -> Settings:
    return Settings()
