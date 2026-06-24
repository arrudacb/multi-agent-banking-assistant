from langchain_core.tools import tool

from src.config.settings import get_settings
from src.db.session import get_db_session
from src.errors.handlers import tool_response, tool_safe
from src.repositories.client_repository import ClientRepository
from src.repositories.credit_repository import CreditRepository
from src.tools.common import log_action


def calculate_score(
    renda_mensal: float,
    tipo_emprego: str,
    despesas: float,
    num_dependentes: int,
    tem_dividas: bool,
) -> int:
    settings = get_settings()
    tipo = tipo_emprego.lower().strip()
    peso_emprego = {
        "formal": settings.peso_emprego_formal,
        "autônomo": settings.peso_emprego_autonomo,
        "autonomo": settings.peso_emprego_autonomo,
        "desempregado": settings.peso_emprego_desempregado,
    }.get(tipo, settings.peso_emprego_desempregado)

    dep_key = min(num_dependentes, 3)
    peso_dep = settings.peso_dependentes.get(dep_key, 30.0)
    peso_div = settings.peso_dividas_sim if tem_dividas else settings.peso_dividas_nao

    raw = (renda_mensal / (despesas + 1)) * settings.peso_renda + peso_emprego + peso_dep + peso_div
    return max(0, min(1000, int(raw)))


@tool
@tool_safe("score_calculation")
def calcular_novo_score(
    renda_mensal: float,
    tipo_emprego: str,
    despesas: float,
    num_dependentes: int,
    tem_dividas: bool,
) -> str:
    """Chame assim que os 5 dados da entrevista estiverem completos (antes de responder ao cliente).

    Args:
        renda_mensal: Renda mensal em reais.
        tipo_emprego: formal, autônomo ou desempregado.
        despesas: Despesas mensais em reais.
        num_dependentes: Número de dependentes (0 ou mais).
        tem_dividas: True se possui dívidas, False caso contrário.
    """
    score = calculate_score(renda_mensal, tipo_emprego, despesas, num_dependentes, tem_dividas)
    log_action(
        "score_calculation",
        "success",
        {
            "renda_mensal": renda_mensal,
            "tipo_emprego": tipo_emprego,
            "despesas": despesas,
            "num_dependentes": num_dependentes,
            "tem_dividas": tem_dividas,
            "score": score,
        },
    )
    return tool_response(
        True,
        f"Novo score calculado: {score} pontos (escala 0-1000).",
        {"score": score},
    )


@tool
@tool_safe("score_update")
def atualizar_score_cliente(cpf: str, novo_score: int) -> str:
    """Chame logo após calcular_novo_score, com o score retornado. Depois chame transfer_to_credito.

    Args:
        cpf: CPF do cliente autenticado.
        novo_score: Score calculado (0-1000).
    """
    with get_db_session() as session:
        credit_repo = CreditRepository(session)
        client_repo = ClientRepository(session)
        approved_limit = credit_repo.get_approved_limit_for_score(novo_score)
        cliente = client_repo.update_score(cpf, novo_score, approved_limit)
        data = client_repo.to_dict(cliente)
        log_action("score_update", "success", data)
        return tool_response(
            True,
            f"Score atualizado para {novo_score}. Limite elegível: R$ {float(approved_limit):,.2f}.",
            data,
        )
