from decimal import Decimal, InvalidOperation

from langchain_core.tools import tool

from src.db.session import get_db_session
from src.errors.handlers import tool_response, tool_safe
from src.repositories.client_repository import ClientRepository
from src.repositories.credit_repository import CreditRepository
from src.tools.common import log_action


@tool
@tool_safe("credit_limit_query")
def consultar_limite_credito(cpf: str) -> str:
    """Consulta o limite de crédito atual do cliente autenticado.

    Args:
        cpf: CPF do cliente autenticado.
    """
    with get_db_session() as session:
        repo = ClientRepository(session)
        cliente = repo.get_by_cpf(cpf)
        if cliente is None:
            return tool_response(False, "Cliente não encontrado.")
        data = {
            "cpf": cliente.cpf,
            "nome": cliente.nome,
            "limite_credito": float(cliente.limite_credito),
            "score": cliente.score,
        }
        log_action("credit_limit_query", "success", data)
        return tool_response(
            True,
            f"Limite atual: R$ {cliente.limite_credito:,.2f}.",
            data,
        )


def _format_limit_message(result: dict) -> str:
    status = result["status"]
    if status == "aprovado":
        return (
            f"Solicitação aprovada! Seu novo limite é R$ {result['limite_atual']:,.2f}."
        )
    if status == "pendente_parcial":
        oferecido = result["limite_oferecido_parcial"]
        solicitado = result["novo_limite_solicitado"]
        return (
            f"Não é possível aprovar R$ {solicitado:,.2f}. "
            f"Com seu score atual, o máximo disponível é R$ {oferecido:,.2f} "
            f"(acima do limite atual de R$ {result['limite_atual']:,.2f}). "
            "Pergunte ao cliente se deseja aceitar esse aumento parcial."
        )
    if status == "aprovado_parcial":
        return (
            f"Aprovação parcial confirmada! Seu novo limite é R$ {result['limite_atual']:,.2f}."
        )
    return (
        f"Solicitação rejeitada. Com seu score atual, o limite máximo aprovável "
        f"é R$ {result['limite_aprovavel_maximo']:,.2f}. "
        "Posso oferecer uma Entrevista de Crédito para reavaliar seu perfil."
    )


@tool
@tool_safe("credit_limit_request")
def solicitar_aumento_limite(cpf: str, novo_limite: float) -> str:
    """Chame imediatamente quando o cliente informar o valor desejado de aumento.

    Args:
        cpf: CPF do cliente autenticado.
        novo_limite: Valor do novo limite desejado em reais (ex.: 12000 para 12 mil).
    """
    try:
        requested = Decimal(str(novo_limite))
    except (InvalidOperation, ValueError):
        return tool_response(False, "Valor de limite inválido. Informe um número positivo.")

    with get_db_session() as session:
        repo = CreditRepository(session)
        result = repo.request_limit_increase(cpf, requested)
        log_action("credit_limit_request", "success", result)
        return tool_response(True, _format_limit_message(result), result)


@tool
@tool_safe("credit_limit_partial_confirm")
def confirmar_aumento_parcial(cpf: str) -> str:
    """Confirma aumento parcial até o limite máximo do score quando o cliente aceitar.

    Args:
        cpf: CPF do cliente autenticado.
    """
    with get_db_session() as session:
        repo = CreditRepository(session)
        result = repo.confirm_partial_increase(cpf)
        log_action("credit_limit_partial_confirm", "success", result)
        return tool_response(True, _format_limit_message(result), result)
