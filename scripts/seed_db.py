"""Seed database with initial clients and score bands."""

from datetime import date
from decimal import Decimal

from sqlalchemy import select

from src.db.models import Cliente, ScoreLimite
from src.db.session import get_db_session
from src.repositories.utils import format_cpf


CLIENTES = [
    {
        "cpf": "123.456.789-00",
        "nome": "Ana Silva",
        "data_nascimento": date(1990, 3, 15),
        "score": 650,
        "limite_credito": Decimal("5000.00"),
    },
    {
        "cpf": "987.654.321-00",
        "nome": "Bruno Costa",
        "data_nascimento": date(1985, 7, 22),
        "score": 820,
        "limite_credito": Decimal("20000.00"),
    },
    {
        "cpf": "111.222.333-44",
        "nome": "Carla Mendes",
        "data_nascimento": date(1995, 11, 8),
        "score": 350,
        "limite_credito": Decimal("2000.00"),
    },
    {
        "cpf": "555.666.777-88",
        "nome": "Diego Alves",
        "data_nascimento": date(1978, 1, 30),
        "score": 480,
        "limite_credito": Decimal("5000.00"),
    },
    {
        "cpf": "999.888.777-66",
        "nome": "Elena Rocha",
        "data_nascimento": date(1992, 9, 12),
        "score": 720,
        "limite_credito": Decimal("10000.00"),
    },
]

SCORE_BANDS = [
    (0, 399, Decimal("2000.00")),
    (400, 599, Decimal("5000.00")),
    (600, 799, Decimal("10000.00")),
    (800, 1000, Decimal("20000.00")),
]


def seed() -> None:
    with get_db_session() as session:
        existing = session.scalars(select(Cliente).limit(1)).first()
        if existing:
            print("Seed já aplicado, pulando.")
            return

        for data in CLIENTES:
            session.add(
                Cliente(
                    cpf=format_cpf(data["cpf"]),
                    nome=data["nome"],
                    data_nascimento=data["data_nascimento"],
                    score=data["score"],
                    limite_credito=data["limite_credito"],
                )
            )

        for score_min, score_max, limite in SCORE_BANDS:
            session.add(
                ScoreLimite(
                    score_minimo=score_min,
                    score_maximo=score_max,
                    limite_aprovavel=limite,
                )
            )

        print("Seed concluído: clientes e faixas de score inseridos.")


if __name__ == "__main__":
    seed()
