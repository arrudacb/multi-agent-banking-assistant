from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import Cliente
from src.errors.exceptions import AuthError, DatabaseError
from src.repositories.utils import format_cpf, normalize_cpf, parse_birth_date


class ClientRepository:
    def __init__(self, session: Session):
        self._session = session

    def get_by_cpf(self, cpf: str) -> Cliente | None:
        normalized = normalize_cpf(cpf)
        stmt = select(Cliente).where(
            Cliente.cpf.in_([normalized, format_cpf(normalized)])
        )
        return self._session.scalars(stmt).first()

    def authenticate(self, cpf: str, birth_date: str) -> Cliente:
        try:
            parsed_date = parse_birth_date(birth_date)
        except ValueError as exc:
            raise AuthError(str(exc)) from exc

        cliente = self.get_by_cpf(cpf)
        if cliente is None:
            raise AuthError("Cliente não encontrado. Verifique o CPF informado.")

        if cliente.data_nascimento != parsed_date:
            raise AuthError("Data de nascimento não confere com nossos registros.")

        return cliente

    def update_score(self, cpf: str, new_score: int, new_limit: Decimal | None = None) -> Cliente:
        cliente = self.get_by_cpf(cpf)
        if cliente is None:
            raise DatabaseError("Cliente não encontrado para atualização de score.")

        cliente.score = max(0, min(1000, new_score))
        if new_limit is not None:
            cliente.limite_credito = max(cliente.limite_credito, new_limit)
        self._session.flush()
        return cliente

    def to_dict(self, cliente: Cliente) -> dict:
        return {
            "cpf": cliente.cpf,
            "nome": cliente.nome,
            "data_nascimento": cliente.data_nascimento.strftime("%d/%m/%Y"),
            "score": cliente.score,
            "limite_credito": float(cliente.limite_credito),
        }
