import logging
import uuid

import streamlit as st

from src.graph.checkpointer import check_redis_connection
from src.graph.workflow import get_graph, get_thread_state, invoke_graph
from src.ui.components import (
    render_chat_messages,
    render_header,
    render_processing_indicator,
    render_sidebar,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@st.cache_resource
def _cached_graph():
    return get_graph()


def main() -> None:
    st.set_page_config(
        page_title="Banco Ágil",
        page_icon="🏦",
        layout="wide",
    )

    render_header()

    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())

    debug = st.sidebar.checkbox("Modo debug", value=False)

    thread_id = st.session_state.thread_id

    try:
        state = get_thread_state(thread_id)
    except Exception:
        logger.exception("Erro ao carregar estado da sessão")
        st.error(
            "Não foi possível inicializar o assistente. Verifique Redis, PostgreSQL "
            "e a configuração do LLM (OPENAI_API_KEY / OPENAI_BASE_URL)."
        )
        return

    render_sidebar(state, debug)

    if not check_redis_connection():
        st.warning(
            "Redis indisponível. O histórico de conversa pode não persistir entre reinícios."
        )

    messages = state.get("messages", [])
    grounded_turns = state.get("grounded_turns") or []

    if st.session_state.get("processing"):
        render_chat_messages(messages, grounded_turns)
        with st.chat_message("user"):
            st.markdown(st.session_state.user_message)
        render_processing_indicator()

        try:
            invoke_graph(st.session_state.user_message, thread_id)
        except Exception:
            logger.exception("Erro ao processar mensagem")
            st.error(
                "Desculpe, ocorreu um erro ao processar sua solicitação. "
                "Por favor, tente novamente."
            )
        finally:
            st.session_state.processing = False
            st.session_state.pop("user_message", None)
        st.rerun()
    else:
        render_chat_messages(messages, grounded_turns)

        if prompt := st.chat_input("Como posso ajudar?"):
            st.session_state.user_message = prompt
            st.session_state.processing = True
            st.rerun()


if __name__ == "__main__":
    main()
