from src.tools.auth import validar_cliente
from src.tools.credit import (
    confirmar_aumento_parcial,
    consultar_limite_credito,
    solicitar_aumento_limite,
)
from src.tools.exchange import obter_cotacao_cambio
from src.tools.routing import (
    transfer_to_cambio,
    transfer_to_credito,
    transfer_to_entrevista,
    transfer_to_triagem,
)
from src.tools.score import atualizar_score_cliente, calcular_novo_score
from src.tools.session import encerrar_atendimento

AGENT_TOOLS = {
    "triagem": [
        validar_cliente,
        transfer_to_credito,
        transfer_to_cambio,
        encerrar_atendimento,
    ],
    "credito": [
        consultar_limite_credito,
        solicitar_aumento_limite,
        confirmar_aumento_parcial,
        transfer_to_entrevista,
        transfer_to_cambio,
        transfer_to_triagem,
        encerrar_atendimento,
    ],
    "entrevista": [
        calcular_novo_score,
        atualizar_score_cliente,
        transfer_to_credito,
        transfer_to_cambio,
        encerrar_atendimento,
    ],
    "cambio": [
        obter_cotacao_cambio,
        transfer_to_credito,
        transfer_to_triagem,
        encerrar_atendimento,
    ],
}
