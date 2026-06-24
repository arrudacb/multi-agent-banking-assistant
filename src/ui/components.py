import html

import streamlit as st

from src.graph.handoff import messages_for_display
from src.ui.styles import BANK_THEME_CSS


def render_header() -> None:
    st.markdown(BANK_THEME_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="main-header">
            <h1>Banco Ágil</h1>
            <p>Seu assistente bancário inteligente</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_grounded_card_html(card: dict) -> str:
    badge = card.get("status_badge") or {"label": "Verificado", "css_class": "badge-verified"}
    badge_class = html.escape(badge.get("css_class", "badge-verified"))
    badge_label = html.escape(badge.get("label", "Verificado"))
    titulo = html.escape(card.get("titulo", ""))
    destaque = html.escape(str(card.get("destaque", "")))

    rows = ""
    for item in card.get("valores") or []:
        label = html.escape(str(item.get("label", "")))
        valor = html.escape(str(item.get("valor", "")))
        rows += (
            f'<div class="grounded-row">'
            f'<span class="grounded-label">{label}</span>'
            f'<span class="grounded-value">{valor}</span>'
            f"</div>"
        )

    ref = card.get("referencia")
    ref_html = ""
    if ref:
        ref_html = (
            f'<div class="grounded-ref">Referência: {html.escape(str(ref))}</div>'
        )

    return f"""
    <div class="grounded-card">
        <div class="grounded-card-header">
            <p class="grounded-card-title">{titulo}</p>
            <span class="grounded-badge {badge_class}">Informação verificada</span>
        </div>
        <div class="grounded-destaque">{destaque}</div>
        {rows}
        {ref_html}
    </div>
    """


def render_assistant_turn(
    llm_text: str | None,
    grounded_cards: list[dict] | None,
    fallback_text: str = "",
) -> None:
    with st.chat_message("assistant"):
        display = llm_text if llm_text is not None else fallback_text
        if display:
            st.markdown(display)
        for card in grounded_cards or []:
            st.markdown(render_grounded_card_html(card), unsafe_allow_html=True)


def render_sidebar(state: dict, debug: bool) -> None:
    with st.sidebar:
        st.header("Sessão")
        authenticated = state.get("authenticated", False)
        if authenticated:
            st.markdown(
                '<span class="status-badge status-ok">Autenticado</span>',
                unsafe_allow_html=True,
            )
            customer = state.get("customer_data") or {}
            if customer.get("nome"):
                st.caption(f"Cliente: {customer['nome']}")
        else:
            st.markdown(
                '<span class="status-badge status-pending">Não autenticado</span>',
                unsafe_allow_html=True,
            )

        if debug:
            st.divider()
            st.caption("Debug — último turno")
            turns = state.get("grounded_turns") or []
            last_turn = turns[-1] if turns else {}
            st.json(
                {
                    "active_agent": state.get("active_agent"),
                    "activity_status": state.get("activity_status"),
                    "auth_attempts": state.get("auth_attempts"),
                    "last_turn_tools": state.get("last_turn_tools"),
                    "last_grounded_cards": state.get("last_grounded_cards"),
                    "tool_payloads": last_turn.get("tool_payloads"),
                    "violations": last_turn.get("violations"),
                }
            )

        st.divider()
        if st.button("Nova conversa", use_container_width=True):
            import uuid

            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.pop("messages_cache", None)
            st.rerun()

        st.markdown("---")
        st.markdown(
            "**Dica:** Informe CPF e data de nascimento para começar. "
            "Peça crédito ou câmbio após autenticação."
        )


def render_chat_messages(
    messages: list,
    grounded_turns: list[dict] | None = None,
) -> None:
    turns = grounded_turns or []
    turn_idx = 0
    ai_buffer: list = []

    for msg in messages:
        role = getattr(msg, "type", "assistant")
        if role == "human":
            if ai_buffer:
                turn = turns[turn_idx] if turn_idx < len(turns) else {}
                last_ai = ai_buffer[-1]
                render_assistant_turn(
                    turn.get("llm_text"),
                    turn.get("cards"),
                    fallback_text=str(last_ai.content or ""),
                )
                turn_idx += 1
                ai_buffer = []
            with st.chat_message("user"):
                st.markdown(msg.content)
        elif role == "ai":
            content = (msg.content or "").strip()
            if not content or content.startswith("Command("):
                continue
            ai_buffer.append(msg)

    if ai_buffer:
        turn = turns[turn_idx] if turn_idx < len(turns) else {}
        last_ai = ai_buffer[-1]
        render_assistant_turn(
            turn.get("llm_text"),
            turn.get("cards"),
            fallback_text=str(last_ai.content or ""),
        )


def render_processing_indicator() -> None:
    with st.chat_message("assistant"):
        st.markdown(
            """
            <div class="processing-indicator">
                <span>Processando</span>
                <span class="processing-dots"><span>·</span><span>·</span><span>·</span></span>
            </div>
            """,
            unsafe_allow_html=True,
        )
