# Agentic AI Learning

Hands-on demos: **Gemini** + **LangChain** + **MCP** + **OCI demo** + **OpenAI Agents SDK**.

## What you'll learn

| Lesson | File | Idea |
|--------|------|------|
| 01 | `lessons/01_hello_llm.py` | Plain Gemini chat via LangChain |
| 02 | `lessons/02_single_tool.py` | Local tools (add / multiply / divide) |
| 03 | `lessons/03_react_agent.py` | Multi-step ReAct loop |
| 04 | `lessons/04_memory_agent.py` | Chat history between turns |
| 05 | `lessons/05_multi_agent.py` | Calculator → Explainer handoff |
| 06 | `lessons/06_chat_cli.py` | Interactive playground |
| 07 | `lessons/07_mcp_tools.py` | Math tools via **MCP server** |
| 08 | `lessons/08_oci_mcp.py` | **OCI** (Oracle Cloud) tools via MCP |
| 09 | `lessons/09_agents_sdk.py` | Same math via **OpenAI Agents SDK** |
| 10 | `lessons/10_manager_handoffs.py` | **Manager + handoffs** to specialists |
| 11 | `lessons/11_guardrails_tracing.py` | **Guardrails + safety + tracing** |
| 12 | `lessons/12_customer_support.py` | **Customer support** desk (manager + tools) |
| 13 | `lessons/13_oci_enterprise_agent.py` | **OCI Enterprise AI Agent** (ADK concepts) |
| 14 | `lessons/14_oracle_ai_vector_search.py` | **Oracle AI Vector Search** (RAG) |
| 15 | `lessons/15_private_agent_factory.py` | **Private Agent Factory** (tenant isolation) |

## Setup

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env and set GOOGLE_API_KEY
```

## Run

```powershell
python lessons/02_single_tool.py   # LangChain
python lessons/07_mcp_tools.py     # LangChain + MCP
python lessons/08_oci_mcp.py       # OCI demo MCP
python lessons/09_agents_sdk.py         # OpenAI Agents SDK
python lessons/10_manager_handoffs.py    # Manager + handoffs
python lessons/11_guardrails_tracing.py  # Guardrails + tracing
python lessons/12_customer_support.py    # Customer support desk
python lessons/13_oci_enterprise_agent.py    # OCI Enterprise AI Agent (ADK)
python lessons/14_oracle_ai_vector_search.py # Oracle AI Vector Search
python lessons/15_private_agent_factory.py   # Private Agent Factory
```

## Layout

```
src/
  tools.py               # LangChain @tool math
  agent.py               # LangChain create_agent wrapper
  mcp_math_server.py     # MCP math server
  mcp_oci_server.py      # MCP OCI demo server
  mcp_client.py          # MCP -> LangChain tools
  agents_sdk_demo.py     # OpenAI Agents SDK (single agent)
  agents_sdk_handoffs.py # Manager + handoffs to specialists
  agents_sdk_safety.py   # Guardrails + local tracing
  customer_support_agent.py  # Demo support desk (Orders/Billing/FAQ)
  oci_enterprise_agent.py    # OCI Generative AI Agents / ADK demo
  oracle_ai_vector_search.py # Oracle AI Vector Search / RAG demo
  private_agent_factory.py   # Factory: blueprint + tenant -> private agent
```

## Two agent frameworks (Oracle course teaches both)

```
LangChain (lessons 02-08):
  @tool  +  create_agent(model, tools)  +  invoke/ainvoke

OpenAI Agents SDK (lessons 09-11):
  @function_tool  +  Agent(...)  +  Runner.run_sync(...)
  Manager handoffs=[MathTutor, CloudHelper]
  input/output/tool guardrails + local LearningTraceProcessor
```

Same pattern everywhere: **model + tools + loop**. Only the library API changes.

## Guardrails + tracing (lesson 11)

```
User message
  -> [input guardrail]  --block--> stop (tripwire)
  -> Agent + tools      (+ TRACE spans)
  -> [output guardrail] --block--> stop (tripwire)
  -> Final answer
```

## Customer support desk (lesson 12)

```
Customer
  -> SupportManager (triage)
       |-- OrdersAgent   (lookup_order)
       |-- BillingAgent  (get_invoice, create_refund_request)
       |-- FAQAgent      (search_faq)
```

## OCI Enterprise AI Agent (lesson 13)

```
Your app (ADK-style):  AgentClient + Agent + setup() + run()
        |
        v
Agent Endpoint (OCI Generative AI Agents)  [demo: simulated with Gemini]
        |-- HOSTED tools: Knowledge Base / RAG
        |-- LOCAL tools:  run in your process when OCI/ADK asks
```

Real tenancy: create Agent Endpoint in Console, set `OCI_AGENT_ENDPOINT_ID`, `pip install oci`.

## Oracle AI Vector Search (lesson 14)

```
documents -> EMBED -> store vectors
user question -> EMBED -> VECTOR_DISTANCE / cosine top-k -> chunks
LLM answers using retrieved chunks (RAG)
```

Demo uses an in-memory index; real Oracle DB uses `VECTOR` columns + `VECTOR_DISTANCE`.

## Private Agent Factory (lesson 15)

```
Blueprint (support|hr) + tenant_id (acme|globex)
    -> Factory.create()
    -> Agent with PRIVATE tools (cannot see other tenants)
```

## Manager + handoffs (lesson 10)

```
User question
    -> Manager (triage only)
         |-- handoff --> MathTutor   (add / multiply / divide)
         |-- handoff --> CloudHelper (OCI demo tools)
```

## MCP + OCI (mental model)

```
Lesson 07: Agent -> MCP Client -> math MCP server
Lesson 08: Agent -> MCP Client -> OCI demo MCP server
Real OCI:  Agent -> MCP Client -> oracle.oci-cloud-mcp-server  (~/.oci/config)
```
