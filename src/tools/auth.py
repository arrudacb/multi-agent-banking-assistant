from langchain_core.tools import tool

from src.db.session import get_db_session
from src.errors.exceptions import AuthError
from src.errors.handlers import tool_response, tool_safe
from src.repositories.client_repository import ClientRepository
from src.tools.common import log_action


@tool
@tool_safe("auth_attempt")
def validar_cliente(cpf: str, data_nascimento: str) -> str:
    """Valida CPF e data de nascimento do cliente no cadastro do banco.

    Args:
        cpf: CPF do cliente (com ou sem máscara).
        data_nascimento: Data de nascimento no formato DD/MM/AAAA.
    """
    with get_db_session() as session:
        repo = ClientRepository(session)
        try:
            cliente = repo.authenticate(cpf, data_nascimento)
            data = repo.to_dict(cliente)
            log_action("auth_attempt", "success", {"cpf": data["cpf"]})
            # Triagem não deve ver score/limite — apenas confirmação de identidade.
            public_data = {"cpf": data["cpf"], "nome": data["nome"]}
            return tool_response(
                True,
                f"Cliente autenticado: {cliente.nome}.",
                {"cliente": public_data, "authenticated": True},
            )
        except AuthError as exc:
            log_action(
                "auth_attempt",
                "failure",
                {"cpf": cpf},
                error_type="AuthError",
                error_message=exc.message,
            )
            raise
