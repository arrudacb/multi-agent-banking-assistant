import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.models import Cliente, ScoreLimite, SolicitacaoAumentoLimite


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Cliente.__table__.create(engine)
    ScoreLimite.__table__.create(engine)
    SolicitacaoAumentoLimite.__table__.create(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def seeded_session(db_session):
    from datetime import date
    from decimal import Decimal

    from src.db.models import Cliente, ScoreLimite

    db_session.add(
        Cliente(
            cpf="123.456.789-00",
            nome="Ana Silva",
            data_nascimento=date(1990, 3, 15),
            score=650,
            limite_credito=Decimal("5000.00"),
        )
    )
    db_session.add(
        ScoreLimite(score_minimo=600, score_maximo=799, limite_aprovavel=Decimal("10000.00"))
    )
    db_session.commit()
    return db_session
