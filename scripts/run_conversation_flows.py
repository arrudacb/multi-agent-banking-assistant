"""Executa fluxos de conversa multi-turno e imprime relatório."""

from __future__ import annotations

import sys
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.integration.conversation_helpers import (
    CLIENTES,
    ai_texts,
    authenticate,
    get_limite_db,
    has_rate_in_text,
    infra_available,
    last_tool_status,
    new_thread,
    reset_ana,
    say,
    tool_names,
    tool_payloads,
)


@dataclass
class FlowResult:
    name: str
    ok: bool
    seconds: float
    detail: str = ""


@dataclass
class Report:
    results: list[FlowResult] = field(default_factory=list)

    def add(self, name: str, ok: bool, seconds: float, detail: str = "") -> None:
        self.results.append(FlowResult(name, ok, seconds, detail))

    def print_summary(self) -> int:
        passed = sum(1 for r in self.results if r.ok)
        failed = len(self.results) - passed
        print("\n" + "=" * 72)
        print("RELATÓRIO — TESTES DE CONVERSA (GRAFO + LLM)")
        print("=" * 72)
        for r in self.results:
            status = "OK  " if r.ok else "FAIL"
            print(f"[{status}] {r.name} ({r.seconds:.1f}s)")
            if r.detail:
                print(f"       {r.detail}")
        print("-" * 72)
        print(f"Total: {len(self.results)} | OK: {passed} | FALHA: {failed}")
        print("=" * 72)
        return 1 if failed else 0


def _run(name: str, fn) -> FlowResult:
    t0 = time.perf_counter()
    try:
        detail = fn()
        return FlowResult(name, True, time.perf_counter() - t0, detail)
    except Exception as exc:
        return FlowResult(
            name,
            False,
            time.perf_counter() - t0,
            f"{exc}\n{traceback.format_exc(limit=2)}",
        )


def flow_auth_limite_ana() -> str:
    reset_ana()
    thread = new_thread()
    ana = CLIENTES["ana"]
    state = authenticate(thread, ana)
    assert state.get("authenticated")
    state = say(thread, "qual é o meu limite de crédito?")
    names = tool_names(state)
    assert "validar_cliente" in tool_names(state)
    assert (
        "consultar_limite_credito" in names
        or "transfer_to_credito" in names
        or state.get("active_agent") == "credito"
    )
    return f"tools={names[-5:]}, agent={state.get('active_agent')}"


def flow_aumento_parcial_ana() -> str:
    reset_ana()
    thread = new_thread()
    authenticate(thread, CLIENTES["ana"])
    state = say(thread, "quero aumentar meu limite para 12 mil")
    status = last_tool_status(state, "solicitar_aumento_limite")
    if status != "pendente_parcial":
        state = say(thread, "12000")
        status = last_tool_status(state, "solicitar_aumento_limite")
    assert status == "pendente_parcial"
    assert get_limite_db(CLIENTES["ana"]["cpf"]) == 5000.0
    return f"status={status}"


def flow_confirmar_parcial_ana() -> str:
    reset_ana()
    thread = new_thread()
    ana = CLIENTES["ana"]
    authenticate(thread, ana)
    say(thread, "aumentar para 12 mil")
    state = say(thread, "sim, aceito")
    assert get_limite_db(ana["cpf"]) == 10000.0
    return f"limite_db=10000, tools={tool_names(state)[-3:]}"


def flow_cambio_bruno() -> str:
    thread = new_thread()
    bruno = CLIENTES["bruno"]
    authenticate(thread, bruno)
    state = say(thread, "qual é a cotação do dólar?")
    names = tool_names(state)
    text = ai_texts(state)
    if "obter_cotacao_cambio" not in names:
        state = say(thread, "USD para BRL")
        names = tool_names(state)
        text = ai_texts(state)
    assert "obter_cotacao_cambio" in names or has_rate_in_text(text)
    return f"tools={names[-5:]}"


def flow_auth_falha() -> str:
    thread = new_thread()
    ana = CLIENTES["ana"]
    say(thread, "oi")
    say(thread, ana["cpf"])
    state = say(thread, "01/01/2000")
    assert not state.get("authenticated")
    return f"auth_attempts={state.get('auth_attempts')}"


def main() -> int:
    ok, reason = infra_available()
    if not ok:
        print(f"Infra indisponível: {reason}")
        return 1

    report = Report()
    flows = [
        ("Conversa — auth + limite (Ana)", flow_auth_limite_ana),
        ("Conversa — aumento parcial 12k (Ana)", flow_aumento_parcial_ana),
        ("Conversa — confirmar parcial (Ana)", flow_confirmar_parcial_ana),
        ("Conversa — câmbio USD (Bruno)", flow_cambio_bruno),
        ("Conversa — auth falha data errada", flow_auth_falha),
    ]
    print("Executando fluxos de conversa (LLM real)...")
    for name, fn in flows:
        print(f"  → {name}...")
        report.results.append(_run(name, fn))
    return report.print_summary()


if __name__ == "__main__":
    raise SystemExit(main())
