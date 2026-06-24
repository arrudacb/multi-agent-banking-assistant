from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cpf: Mapped[str] = mapped_column(String(14), unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(255), nullable=False)
    data_nascimento: Mapped[date] = mapped_column(Date, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    limite_credito: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class ScoreLimite(Base):
    __tablename__ = "score_limites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    score_minimo: Mapped[int] = mapped_column(Integer, nullable=False)
    score_maximo: Mapped[int] = mapped_column(Integer, nullable=False)
    limite_aprovavel: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class SolicitacaoAumentoLimite(Base):
    __tablename__ = "solicitacoes_aumento_limite"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cpf_cliente: Mapped[str] = mapped_column(String(14), nullable=False, index=True)
    data_hora_solicitacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    limite_atual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    novo_limite_solicitado: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status_pedido: Mapped[str] = mapped_column(String(20), nullable=False)


class ActionLog(Base):
    __tablename__ = "action_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    cpf_cliente: Mapped[str | None] = mapped_column(String(14), nullable=True)
    agent_name: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    error_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
