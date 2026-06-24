from decimal import Decimal

import pytest

from src.repositories.credit_repository import CreditRepository


@pytest.mark.unit
def test_credit_approval(seeded_session):
    repo = CreditRepository(seeded_session)
    result = repo.request_limit_increase("123.456.789-00", Decimal("8000.00"))
    assert result["status"] == "aprovado"
    assert result["limite_atual"] == 8000.0


@pytest.mark.unit
def test_credit_partial_pending(seeded_session):
    repo = CreditRepository(seeded_session)
    result = repo.request_limit_increase("123.456.789-00", Decimal("15000.00"))
    assert result["status"] == "pendente_parcial"
    assert result["limite_atual"] == 5000.0
    assert result["limite_oferecido_parcial"] == 10000.0


@pytest.mark.unit
def test_credit_partial_confirm(seeded_session):
    repo = CreditRepository(seeded_session)
    repo.request_limit_increase("123.456.789-00", Decimal("15000.00"))
    result = repo.confirm_partial_increase("123.456.789-00")
    assert result["status"] == "aprovado_parcial"
    assert result["limite_atual"] == 10000.0


@pytest.mark.unit
def test_credit_rejection_when_already_at_max(seeded_session):
    from sqlalchemy import select

    from src.db.models import Cliente

    cliente = seeded_session.scalars(select(Cliente)).first()
    cliente.limite_credito = Decimal("10000.00")
    seeded_session.flush()

    repo = CreditRepository(seeded_session)
    result = repo.request_limit_increase("123.456.789-00", Decimal("15000.00"))
    assert result["status"] == "rejeitado"


@pytest.mark.unit
def test_approved_limit_for_score(seeded_session):
    repo = CreditRepository(seeded_session)
    limit = repo.get_approved_limit_for_score(650)
    assert limit == Decimal("10000.00")


@pytest.mark.unit
def test_score_update_never_lowers_limit(seeded_session):
    from src.repositories.client_repository import ClientRepository

    client_repo = ClientRepository(seeded_session)
    client_repo.update_score("123.456.789-00", 300, Decimal("2000.00"))
    cliente = client_repo.get_by_cpf("123.456.789-00")
    assert float(cliente.limite_credito) == 5000.0
