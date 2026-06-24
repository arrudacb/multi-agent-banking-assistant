import pytest

from src.errors.exceptions import AuthError, ValidationError
from src.errors.handlers import ERROR_MESSAGES, map_exception


@pytest.mark.unit
def test_error_messages_defined():
    assert "AuthError" in ERROR_MESSAGES
    assert "DatabaseError" in ERROR_MESSAGES


@pytest.mark.unit
def test_map_value_error():
    exc = map_exception(ValueError("campo inválido"))
    assert isinstance(exc, ValidationError)
