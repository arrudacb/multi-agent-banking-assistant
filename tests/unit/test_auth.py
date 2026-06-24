import pytest

from src.errors.exceptions import AuthError
from src.repositories.client_repository import ClientRepository


@pytest.mark.unit
def test_authenticate_success(seeded_session):
    repo = ClientRepository(seeded_session)
    cliente = repo.authenticate("123.456.789-00", "15/03/1990")
    assert cliente.nome == "Ana Silva"


@pytest.mark.unit
def test_authenticate_wrong_birth_date(seeded_session):
    repo = ClientRepository(seeded_session)
    with pytest.raises(AuthError):
        repo.authenticate("123.456.789-00", "01/01/2000")


@pytest.mark.unit
def test_authenticate_unknown_cpf(seeded_session):
    repo = ClientRepository(seeded_session)
    with pytest.raises(AuthError):
        repo.authenticate("000.000.000-00", "15/03/1990")


@pytest.mark.unit
def test_normalize_cpf():
    from src.repositories.utils import format_cpf, normalize_cpf

    assert normalize_cpf("123.456.789-00") == "12345678900"
    assert format_cpf("12345678900") == "123.456.789-00"
