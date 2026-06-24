"""Simula fluxos do Banco Ágil com diferentes clientes e gera relatório."""

from __future__ import annotations

import json
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text

from src.db.session import get_db_session
from src.graph.nodes import _process_tool_effects
from src.graph.workflow import get_graph, invoke_graph
from src.tools.auth import validar_cliente
from src.tools.credit import consultar_limite_credito, solicitar_aumento_limite
from src.tools.exchange import obter_cotacao_cambio
from src.tools.routing import transfer_to_cambio, transfer_to_credito
from src.tools.score import atualizar_score_cliente, calcular_novo_score

CLIENTES = [
    {
        "nome": "Ana Silva",
        "cpf": "123.456.789-00",
        "nascimento": "15/03/1990",
        "score": 650,
        "limite": 5000.0,
    },
    {
        "nome": "Bruno Costa",
        "cpf": "987.654.321-00",
        "nascimento": "22/07/1985",
        "score": 820,
        "limite": 20000.0,
    },
    {
        "nome": "Carla Mendes",
        "cpf": "111.222.333-44",
        "nascimento": "08/11/1995",
        "score": 350,
        "limite": 2000.0,
    },
    {
        "nome": "Diego Alves",
        "cpf": "555.666.777-88",
        "nascimento": "30/01/1978",
        "score": 480,
        "limite": 5000.0,
    },
    {
        "nome": "Elena Rocha",
        "cpf": "999.888.777-66",
        "nascimento": "12/09/1992",
        "score": 720,
        "limite": 10000.0,
    },
]


@dataclass
class CaseResult:
    name: str
    ok: bool
    detail: str = ""


@dataclass
class FlowReport:
    started_at: str = field(default_factory=lambda: datetime.now().isoformat())
    results: list[CaseResult] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str = "") -> None:
        self.results.append(CaseResult(name, ok, detail))

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.ok)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if not r.ok)

    def print_summary(self) -> None:
        print("\n" + "=" * 72)
        print("RELATÓRIO DE SIMULAÇÕES — BANCO ÁGIL")
        print("=" * 72)
        print(f"Início: {self.started_at}")
        print(f"Total: {len(self.results)} | OK: {self.passed} | FALHA: {self.failed}")
        print("-" * 72)
        for r in self.results:
            status = "OK  " if r.ok else "FAIL"
            print(f"[{status}] {r.name}")
            if r.detail:
                print(f"       {r.detail}")
        print("=" * 72)
        if self.failed:
            print("RESULTADO: COM FALHAS")
        else:
            print("RESULTADO: 100% DOS CASOS SIMULADOS PASSARAM")


def _payload(raw: str) -> dict:
    return json.loads(raw)


def simulate_auth(report: FlowReport) -> None:
    for c in CLIENTES:
        raw = validar_cliente.invoke({"cpf": c["cpf"], "data_nascimento": c["nascimento"]})
        p = _payload(raw)
        report.add(
            f"Auth — {c['nome']}",
            p.get("success") and p["data"]["cliente"]["nome"] == c["nome"],
            p.get("message", ""),
        )

    raw = validar_cliente.invoke(
        {"cpf": "123.456.789-00", "data_nascimento": "01/01/2000"}
    )
    p = _payload(raw)
    report.add("Auth — data incorreta (Ana)", not p.get("success"), p.get("message", ""))


def simulate_credit(report: FlowReport) -> None:
    scenarios = [
        ("Ana Silva", "123.456.789-00", 7000, "aprovado", 7000),
        ("Ana Silva", "123.456.789-00", 12000, "pendente_parcial", 10000),
        ("Bruno Costa", "987.654.321-00", 25000, "rejeitado", 20000),
        ("Carla Mendes", "111.222.333-44", 5000, "rejeitado", 2000),
        ("Elena Rocha", "999.888.777-66", 15000, "rejeitado", 10000),
        ("Diego Alves", "555.666.777-88", 8000, "rejeitado", 5000),
    ]
    for nome, cpf, valor, esperado, limite_ref in scenarios:
        limite_raw = consultar_limite_credito.invoke({"cpf": cpf})
        limite_p = _payload(limite_raw)
        report.add(
            f"Crédito — consulta limite {nome}",
            limite_p.get("success"),
            limite_p.get("message", ""),
        )

        aumento_raw = solicitar_aumento_limite.invoke({"cpf": cpf, "novo_limite": valor})
        aumento_p = _payload(aumento_raw)
        status = aumento_p.get("data", {}).get("status")
        ok = aumento_p.get("success") and status == esperado
        report.add(
            f"Crédito — aumento {nome} → R$ {valor:,}",
            ok,
            f"status={status}, msg={aumento_p.get('message', '')}",
        )

    from src.tools.credit import confirmar_aumento_parcial

    confirm_raw = confirmar_aumento_parcial.invoke({"cpf": "123.456.789-00"})
    confirm_p = _payload(confirm_raw)
    report.add(
        "Crédito — confirmar parcial Ana Silva",
        confirm_p.get("success")
        and confirm_p.get("data", {}).get("status") == "aprovado_parcial",
        confirm_p.get("message", ""),
    )


def simulate_exchange(report: FlowReport) -> None:
    ok_raw = obter_cotacao_cambio.invoke({"moeda_origem": "USD", "moeda_destino": "BRL"})
    ok_p = _payload(ok_raw)
    report.add(
        "Câmbio — USD/BRL",
        ok_p.get("success") and ok_p.get("data", {}).get("rate") is not None,
        ok_p.get("message", ""),
    )

    bad_raw = obter_cotacao_cambio.invoke({"moeda_origem": "IEN", "moeda_destino": "BRL"})
    bad_p = _payload(bad_raw)
    report.add(
        "Câmbio — IEN/BRL (moeda inválida)",
        not bad_p.get("success") and "não encontrada" in bad_p.get("message", "").lower(),
        bad_p.get("message", ""),
    )


def simulate_interview(report: FlowReport) -> None:
    cpf = "123.456.789-00"
    score_raw = calcular_novo_score.invoke(
        {
            "renda_mensal": 8000,
            "tipo_emprego": "formal",
            "despesas": 3000,
            "num_dependentes": 1,
            "tem_dividas": False,
        }
    )
    score_p = _payload(score_raw)
    novo_score = score_p.get("data", {}).get("score")
    report.add(
        "Entrevista — calcular_novo_score (Ana)",
        score_p.get("success") and novo_score is not None,
        f"score={novo_score}",
    )

    if novo_score:
        upd_raw = atualizar_score_cliente.invoke({"cpf": cpf, "novo_score": novo_score})
        upd_p = _payload(upd_raw)
        report.add(
            "Entrevista — atualizar_score_cliente (Ana)",
            upd_p.get("success"),
            upd_p.get("message", ""),
        )


def simulate_handoffs(report: FlowReport) -> None:
    from langchain_core.messages import HumanMessage, ToolMessage

    for tool_name, target in [
        ("transfer_to_credito", "credito"),
        ("transfer_to_cambio", "cambio"),
    ]:
        messages = [
            HumanMessage(content="teste"),
            ToolMessage(
                content=transfer_to_credito.invoke({})
                if tool_name == "transfer_to_credito"
                else transfer_to_cambio.invoke({}),
                name=tool_name,
                tool_call_id="1",
            ),
        ]
        effects = _process_tool_effects(messages)
        report.add(
            f"Grafo — handoff {tool_name}",
            effects.get("active_agent") == target,
            f"active_agent={effects.get('active_agent')}",
        )


def simulate_graph_smoke(report: FlowReport) -> None:
    """Smoke do grafo com Redis + LLM (opcional)."""
    try:
        from src.graph.checkpointer import check_redis_connection

        if not check_redis_connection():
            report.add("Grafo — Redis", False, "Redis indisponível")
            return
        report.add("Grafo — Redis", True, "conectado")

        thread_id = f"sim-{uuid.uuid4()}"
        get_graph()
        invoke_graph("oi", thread_id)
        report.add("Grafo — invoke triagem (oi)", True, f"thread={thread_id[:8]}...")
    except Exception as exc:
        report.add("Grafo — invoke triagem", False, str(exc))


def query_database() -> None:
    print("\n" + "=" * 72)
    print("CONSULTAS AO BANCO (PostgreSQL)")
    print("=" * 72)

    queries = {
        "Clientes": """
            SELECT cpf, nome, score, limite_credito
            FROM clientes ORDER BY nome
        """,
        "Faixas de score": """
            SELECT score_minimo, score_maximo, limite_aprovavel
            FROM score_limites ORDER BY score_minimo
        """,
        "Solicitações de aumento (últimas 15)": """
            SELECT cpf_cliente, limite_atual, novo_limite_solicitado,
                   status_pedido, data_hora_solicitacao
            FROM solicitacoes_aumento_limite
            ORDER BY data_hora_solicitacao DESC LIMIT 15
        """,
        "Action logs por tipo": """
            SELECT action_type, status, COUNT(*) AS total
            FROM action_logs
            GROUP BY action_type, status
            ORDER BY action_type, status
        """,
        "Últimos 10 action logs": """
            SELECT created_at, action_type, status, agent_name, cpf_cliente
            FROM action_logs
            ORDER BY created_at DESC LIMIT 10
        """,
    }

    with get_db_session() as session:
        for title, sql in queries.items():
            print(f"\n### {title}")
            print("-" * 72)
            rows = session.execute(text(sql)).mappings().all()
            if not rows:
                print("(vazio)")
                continue
            cols = rows[0].keys()
            print(" | ".join(cols))
            for row in rows:
                print(" | ".join(str(row[c]) for c in cols))


def reset_clients_to_seed() -> None:
    """Restaura clientes ao estado do seed para simulações reproduzíveis."""
    seed_data = [
        ("123.456.789-00", 650, "5000.00"),
        ("987.654.321-00", 820, "20000.00"),
        ("111.222.333-44", 350, "2000.00"),
        ("555.666.777-88", 480, "5000.00"),
        ("999.888.777-66", 720, "10000.00"),
    ]
    with get_db_session() as session:
        for cpf, score, limite in seed_data:
            session.execute(
                text(
                    "UPDATE clientes SET score = :score, limite_credito = :limite "
                    "WHERE cpf = :cpf"
                ),
                {"cpf": cpf, "score": score, "limite": limite},
            )


def main() -> int:
    report = FlowReport()
    print("Restaurando clientes ao seed...")
    reset_clients_to_seed()
    print("Executando simulações...")
    simulate_auth(report)
    simulate_credit(report)
    simulate_exchange(report)
    simulate_interview(report)
    simulate_handoffs(report)
    simulate_graph_smoke(report)
    report.print_summary()
    query_database()
    return 1 if report.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
