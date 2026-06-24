from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import ScoreLimite, SolicitacaoAumentoLimite
from src.errors.exceptions import DatabaseError, ValidationError
from src.repositories.client_repository import ClientRepository


class CreditRepository:
    def __init__(self, session: Session):
        self._session = session
        self._clients = ClientRepository(session)

    def get_approved_limit_for_score(self, score: int) -> Decimal:
        stmt = select(ScoreLimite).where(
            ScoreLimite.score_minimo <= score,
            ScoreLimite.score_maximo >= score,
        )
        band = self._session.scalars(stmt).first()
        if band is None:
            raise DatabaseError("Faixa de score não configurada.")
        return band.limite_aprovavel

    def _get_pending_partial(self, cpf: str) -> SolicitacaoAumentoLimite | None:
        cliente = self._clients.get_by_cpf(cpf)
        if cliente is None:
            return None
        stmt = (
            select(SolicitacaoAumentoLimite)
            .where(
                SolicitacaoAumentoLimite.cpf_cliente == cliente.cpf,
                SolicitacaoAumentoLimite.status_pedido == "pendente_parcial",
            )
            .order_by(SolicitacaoAumentoLimite.data_hora_solicitacao.desc())
            .limit(1)
        )
        return self._session.scalars(stmt).first()

    def request_limit_increase(
        self,
        cpf: str,
        requested_limit: Decimal,
    ) -> dict:
        cliente = self._clients.get_by_cpf(cpf)
        if cliente is None:
            raise ValidationError("Cliente não autenticado ou não encontrado.")

        if requested_limit <= cliente.limite_credito:
            raise ValidationError(
                "O novo limite solicitado deve ser maior que o limite atual."
            )

        approved_limit = self.get_approved_limit_for_score(cliente.score)
        limite_atual = cliente.limite_credito

        if approved_limit <= limite_atual:
            status = "rejeitado"
            solicitacao = SolicitacaoAumentoLimite(
                cpf_cliente=cliente.cpf,
                data_hora_solicitacao=datetime.now(timezone.utc),
                limite_atual=limite_atual,
                novo_limite_solicitado=requested_limit,
                status_pedido=status,
            )
            self._session.add(solicitacao)
            self._session.flush()
            return self._build_result(
                cliente,
                status,
                requested_limit,
                approved_limit,
                limite_concedido=None,
            )

        if requested_limit <= approved_limit:
            status = "aprovado"
            limite_concedido = requested_limit
            cliente.limite_credito = max(limite_atual, limite_concedido)
        else:
            status = "pendente_parcial"
            limite_concedido = approved_limit

        solicitacao = SolicitacaoAumentoLimite(
            cpf_cliente=cliente.cpf,
            data_hora_solicitacao=datetime.now(timezone.utc),
            limite_atual=limite_atual,
            novo_limite_solicitado=requested_limit,
            status_pedido=status,
        )
        self._session.add(solicitacao)
        self._session.flush()

        return self._build_result(
            cliente,
            status,
            requested_limit,
            approved_limit,
            limite_concedido=limite_concedido,
        )

    def confirm_partial_increase(self, cpf: str) -> dict:
        cliente = self._clients.get_by_cpf(cpf)
        if cliente is None:
            raise ValidationError("Cliente não autenticado ou não encontrado.")

        pending = self._get_pending_partial(cpf)
        if pending is None:
            raise ValidationError("Não há oferta de aumento parcial pendente para este cliente.")

        approved_limit = self.get_approved_limit_for_score(cliente.score)
        limite_atual = cliente.limite_credito

        if approved_limit <= limite_atual:
            pending.status_pedido = "rejeitado"
            self._session.flush()
            raise ValidationError(
                "Não há limite superior ao atual disponível para aprovação parcial."
            )

        pending.status_pedido = "aprovado_parcial"
        cliente.limite_credito = max(limite_atual, approved_limit)
        self._session.flush()

        return self._build_result(
            cliente,
            "aprovado_parcial",
            Decimal(str(pending.novo_limite_solicitado)),
            approved_limit,
            limite_concedido=cliente.limite_credito,
        )

    def _build_result(
        self,
        cliente,
        status: str,
        requested_limit: Decimal,
        approved_limit: Decimal,
        limite_concedido: Decimal | None,
    ) -> dict:
        return {
            "status": status,
            "limite_atual": float(cliente.limite_credito),
            "limite_aprovavel_maximo": float(approved_limit),
            "novo_limite_solicitado": float(requested_limit),
            "limite_oferecido_parcial": float(limite_concedido)
            if limite_concedido is not None and status in ("pendente_parcial", "aprovado_parcial")
            else None,
            "score": cliente.score,
        }
