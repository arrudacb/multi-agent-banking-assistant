# Banco Ágil — Assistente Bancário Inteligente

Projeto de portfólio: assistente conversacional para um **banco digital fictício**, com orquestração multi-agente (LangGraph), persistência PostgreSQL, sessões em Redis e interface Streamlit.

Repositório: [github.com/arrudacb/multi-agent-banking-assistant](https://github.com/arrudacb/multi-agent-banking-assistant)

O LLM foi **testado em produção de desenvolvimento com [DeepSeek](https://api.deepseek.com/)** via API compatível com OpenAI (`deepseek-chat`, temperatura `0.3`).

---

## 1. Visão geral

O **Banco Ágil** conduz o cliente por fluxos integrados em um único chat:

| Agente | Responsabilidade |
|--------|------------------|
| **Triagem** | Saudação, autenticação (CPF + data de nascimento) e roteamento |
| **Crédito** | Consulta de limite, solicitação e confirmação de aumento |
| **Entrevista de Crédito** | Reavaliação de score com 5 perguntas objetivas |
| **Câmbio** | Cotação em tempo real (Frankfurter API) |

O usuário interage com **um único assistente**; handoffs entre agentes são invisíveis.

---

## 2. Arquitetura

```mermaid
flowchart TD
    UI[Streamlit] --> Graph[LangGraph StateGraph]
    Graph --> EntryRouter[entry_router]
    EntryRouter -->|continuidade| ActiveAgent[Agente ativo]
    EntryRouter -->|nova sessão| Triagem[triagem ReAct]
    Triagem --> Credito[credito ReAct]
    Triagem --> Cambio[cambio ReAct]
    Credito --> Entrevista[entrevista ReAct]
    Entrevista --> Credito
    Graph --> Guardrails[grounded_cards + output_guard]
    Guardrails --> UI
    Graph --> Redis[(Redis Checkpointer)]
    Tools[Tools escopadas] --> Postgres[(PostgreSQL)]
    Tools --> Frankfurter[Frankfurter API]
    Tools -->|Command handoff| Graph
```

### Camadas principais

| Camada | Responsabilidade |
|--------|------------------|
| `src/graph/` | StateGraph, `entry_router`, nós ReAct, guardrails pós-agente |
| `src/agents/` | Prompts, escopo de tools, factory de subgraphs |
| `src/guardrails/` | Cards determinísticos + sanitização de texto LLM |
| `src/tools/` | Auth, crédito, score, câmbio, handoffs via `Command` |
| `src/repositories/` | PostgreSQL (clientes, crédito, `action_logs`) |
| `src/ui/` | Chat Streamlit com cards verificados |
| `app.py` | Entry point da interface |

### Padrões LangGraph

- **`entry_router`**: evita re-triagem quando `activity_status=in_progress`
- **Handoffs**: tools `transfer_to_*` retornam `Command(goto=..., graph=Command.PARENT)`
- **ReAct**: o LLM decide quando chamar tools
- **Redis**: checkpoint de sessão por `thread_id`

---

## 3. Funcionalidades

### Triagem
- Coleta CPF e data de nascimento (DD/MM/AAAA)
- Validação no PostgreSQL (`validar_cliente`)
- Máximo 3 tentativas de autenticação
- Roteamento silencioso para crédito ou câmbio

### Crédito
- Consulta de limite atual
- Solicitação de aumento com aprovação por faixa de score
- **Aprovação parcial** (`pendente_parcial` → `confirmar_aumento_parcial`)
- Oferta de Entrevista de Crédito quando rejeitado
- Limite nunca é reduzido após atualização de score

### Entrevista de Crédito
- Coleta: renda, emprego, despesas, dependentes, dívidas
- Cálculo de score (fórmula ponderada configurável)
- Persistência no PostgreSQL e retorno ao agente de crédito

### Câmbio
- Cotação USD/EUR → BRL via Frankfurter
- Mensagem específica para moeda ISO inválida (404)
- Retry em falhas transitórias de rede

### Interface
- Mensagem do usuário aparece imediatamente; indicador "Processando" durante inferência
- Entre duas mensagens do cliente, só a **última resposta da IA** é exibida
- **Cards verificados** para fatos financeiros (limite, cotação, score, status de pedido)

### Transversal
- Encerramento explícito (`encerrar_atendimento`)
- Logs de ações em `action_logs`
- Tratamento de erros tipado (`@tool_safe`, nó `error_handler`)
- Modo debug na sidebar (tools, payloads, violações de guardrail)

---

## 4. Guardrails contra informações falsas

Modelo **híbrido**: o LLM mantém tom conversacional; números críticos vêm de código.

| Camada | Onde | O que faz |
|--------|------|-----------|
| Fonte única | `repositories/` + `tools/` | Limite, score, aprovação e cotação vêm do DB/API |
| Escopo | `scopes.py` | Triagem não consulta limite; câmbio não altera score |
| Isolamento | `nodes.py` | Triagem só vê `nome`/`cpf` no prompt |
| **P1 — Cards grounded** | `grounded_messages.py` + UI | Cards HTML a partir do JSON das tools (`success=True`) |
| **P2 — Output guard** | `output_guard.py` | Bloqueia valores monetários/score no texto sem tool; log `guardrail_violation` |
| **P3 — Prompts** | `prompts.py` | Regra: não informar fatos financeiros no texto |
| **P4 — Contexto** | `factory.py` | Bloco "Fatos confirmados neste turno" + temperatura `0.3` |

Fluxo por turno na UI:
1. Texto conversacional do LLM (sanitizado se necessário)
2. Cards com badge **"Informação verificada"** abaixo, quando tools retornaram dados

---

## 5. Stack e LLM

| Componente | Escolha | Justificativa |
|------------|---------|---------------|
| Orquestração | **LangGraph + ReAct** | Grafo explícito com `Command`, roteamento condicional e checkpoint nativo; o LLM decide quando chamar tools |
| LLM | **DeepSeek** (`deepseek-chat`) | Testado neste projeto via API compatível com OpenAI; bom equilíbrio de qualidade e custo para ReAct multi-turno |
| Temperatura | `0.3` | Consistência nas decisões de tool-use sem sacrificar naturalidade na conversa |
| Banco | **PostgreSQL 16** | Persistência relacional robusta; JSONB em `action_logs` para auditoria |
| Sessão | **Redis** | Checkpoint de conversa entre reinícios e suporte a múltiplas instâncias do grafo |
| Câmbio | **Frankfurter API** | Gratuita, sem chave, cotações confiáveis em tempo real |
| UI | **Streamlit** | Prototipação rápida de chat interativo com feedback visual (cards, indicador de processamento) |
| Ambiente local | **Docker Compose** | Stack completa reproduzível (Postgres + Redis + app) com um comando |

Qualquer provedor compatível com a API OpenAI (OpenAI, DeepSeek, etc.) funciona ajustando as variáveis abaixo.

### Configuração do LLM (`.env`)

```env
OPENAI_API_KEY=sua-chave-deepseek
OPENAI_MODEL=deepseek-chat
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_TEMPERATURE=0.3
```

---

## 6. Como executar

> **Observação:** os procedimentos abaixo servem para **teste e desenvolvimento local**. Não são uma configuração robusta para produção — faltam, entre outros, camadas de segurança, secrets management, TLS, escalabilidade horizontal, monitoramento, backups automatizados e hardening de rede.

### Pré-requisitos

- Docker e Docker Compose
- Chave de API DeepSeek (ou outro provedor compatível)

### Docker (recomendado)

```bash
cp .env.example .env
# Edite .env com sua OPENAI_API_KEY

docker compose up --build
```

Acesse: http://localhost:8501

### Local (sem Docker)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Postgres + Redis (ex.: docker compose up postgres redis -d)
alembic upgrade head
python scripts/seed_db.py
streamlit run app.py
```

### Cenários de teste manual

1. **Auth + limite**: CPF `123.456.789-00`, nascimento `15/03/1990` → pedir limite (card com R$ 5.000,00)
2. **Aumento parcial**: mesma Ana → pedir R$ 12.000 → aceitar parcial → limite R$ 10.000
3. **Entrevista**: CPF `111.222.333-44` → aumento alto → aceitar entrevista → informar 5 dados
4. **Câmbio**: autenticar Bruno → cotação USD/BRL (card com taxa e data)
5. **Auth falha**: CPF correto + data errada 3 vezes

---

## Apresentação

Abra [`docs/apresentacao.html`](docs/apresentacao.html) no **Chrome** ou **Edge** (duplo clique no arquivo).

| Ação | Tecla |
|------|-------|
| Próximo slide | → ou Espaço |
| Slide anterior | ← |
| Tela cheia | F11 |
| Exportar PDF | Ctrl+P → Salvar como PDF |

13 slides: contexto, arquitetura em cascata (SVG), agentes, guardrails, demo, interface (screenshot), stack, testes e aprendizados. Não precisa de extensão nem de internet (exceto fonte opcional).

---

## 7. Testes

```bash
pytest -m unit              # 29 testes — offline, rápido
pytest -m network           # Frankfurter API
pytest -m llm               # 5 fluxos conversa + DeepSeek + Redis
pytest                      # suite completa
```

Scripts auxiliares:

```bash
python scripts/run_flow_simulations.py      # simulações de tools
python scripts/run_conversation_flows.py    # fluxos multi-turno com LLM
```

---

## 8. Estrutura do repositório

```
├── docs/
│   └── apresentacao.html           # Slides para apresentação (navegador)
├── app.py                      # Streamlit
├── docker-compose.yml
├── Dockerfile
├── alembic/                    # Migrations
├── scripts/
│   ├── seed_db.py              # Clientes de teste
│   ├── run_flow_simulations.py
│   └── run_conversation_flows.py
├── src/
│   ├── agents/                 # Prompts, scopes, factory ReAct
│   ├── guardrails/             # Cards grounded + output guard
│   ├── graph/                  # LangGraph workflow
│   ├── tools/                  # Tools com Command handoffs
│   ├── repositories/           # Postgres
│   ├── llm/                    # Factory ChatOpenAI
│   └── ui/                     # Componentes Streamlit
└── tests/
    ├── unit/
    └── integration/
```

---

## 9. Clientes de teste (seed)

| Nome | CPF | Nascimento | Score | Limite |
|------|-----|------------|-------|--------|
| Ana Silva | 123.456.789-00 | 15/03/1990 | 650 | R$ 5.000 |
| Bruno Costa | 987.654.321-00 | 22/07/1985 | 820 | R$ 20.000 |
| Carla Mendes | 111.222.333-44 | 08/11/1995 | 350 | R$ 2.000 |
| Diego Alves | 555.666.777-88 | 30/01/1978 | 480 | R$ 5.000 |
| Elena Rocha | 999.888.777-66 | 12/09/1992 | 720 | R$ 10.000 |

---

## 10. Desafios e aprendizados

Esta seção registra problemas reais encontrados durante o desenvolvimento e como foram resolvidos.

### Handoffs invisíveis sem perder controle do grafo

**Problema:** transferir entre agentes sem o cliente perceber "departamentos" ou mensagens vazias de transição.

**Aprendizado:** handoffs via tools que retornam `Command(goto=..., graph=Command.PARENT)` mantêm o ReAct natural e centralizam o roteamento no grafo pai. Prompts proíbem explicitamente frases como "vou transferir" ou "aguarde".

### Tools avaliadas só do turno atual

**Problema:** após handoff encadeado (triagem → crédito no mesmo invoke), efeitos de tools de turnos anteriores eram reprocessados.

**Aprendizado:** `tool_messages_in_turn()` isola mensagens após a última `HumanMessage`. Auth, handoffs e guardrails passaram a usar essa função — evita bugs sutis em conversas longas.

### Alucinação de valores financeiros

**Problema:** o LLM podia informar limite, cotação ou status de aprovação no texto **sem** chamar a tool.

**Aprendizado:** prompts sozinhos não bastam. A solução foi em camadas:
- **Cards determinísticos** (`grounded_messages.py`) com valores do JSON da tool
- **Output guard** (`output_guard.py`) que bloqueia ou remove números sem evidência
- **Temperatura 0.3** e bloco de fatos confirmados no system prompt

Experiência híbrida: conversa fluida do LLM + números críticos 100% ancorados em DB/API.

### Aprovação parcial de limite

**Problema:** cliente pede valor acima do score; precisava oferecer o máximo disponível e confirmar em turno seguinte.

**Aprendizado:** status `pendente_parcial` + tool `confirmar_aumento_parcial` + regra de nunca reduzir limite (`max` no repositório). Cards exibem solicitado vs. concedido com badge de status.

### Re-triagem indevida

**Problema:** a cada mensagem o fluxo voltava à triagem.

**Aprendizado:** `entry_router` determinístico lê `active_agent` e `activity_status` — continuidade sem classificador de intenção por palavras-chave.

### Frankfurter e moedas inválidas

**Problema:** 404 da API virava mensagem genérica "serviço indisponível".

**Aprendizado:** detectar `currency_not_found` (404 ou rate ausente) e retornar `ValidationError` com orientação de códigos ISO — melhor UX que retry cego.

### UI responsiva durante inferência

**Problema:** mensagem do usuário só aparecia após o LLM responder; sensação de travamento.

**Aprendizado:** padrão Streamlit com `processing` flag + `st.rerun()`: exibe input imediatamente, indicador "Processando", depois resultado. Entre turnos, `messages_for_display` mostra só a última resposta da IA por bloco.

### Testes com LLM real (DeepSeek)

**Problema:** testes unitários não cobrem comportamento conversacional multi-turno.

**Aprendizado:** suite `pytest -m llm` com 5 fluxos (auth, limite, parcial, câmbio, auth falha) + asserts nos **cards grounded**, não só no texto do LLM. DeepSeek mostrou-se adequado para ReAct com handoffs, com latência aceitável (~15 s por fluxo completo).

### Escopo de agentes como guardrail estrutural

**Problema:** triagem não deve ver score/limite; câmbio não deve alterar crédito.

**Aprendizado:** `scopes.py` limita tools por agente; `nodes.py` filtra `customer_data` na triagem; guard de autenticação redireciona agentes especializados. Guardrails de prompt complementam, mas a estrutura impede ações impossíveis.

---

## Licença

Projeto de portfólio — uso livre para referência e adaptação.
