"""
=============================================================================
OPENAI AGENTS SDK  (what your Oracle course calls the "Agent stack / Agents SDK")
=============================================================================

WHY THIS EXISTS
---------------
Your Oracle Agentic AI Foundations path teaches TWO ways to build agents:

  1) LangChain / LangGraph     ->  what we used in lessons 01-08
       create_agent(model, tools) + @tool

  2) OpenAI Agents SDK         ->  THIS FILE (lesson 09)
       Agent(...) + Runner.run_sync(...) + @function_tool

Same idea (LLM + tools + loop). Different library / API style.

WHAT IS AN "AGENT SDK"?
-----------------------
An SDK = Software Development Kit = ready-made building blocks.

"Agents SDK" means: you do NOT write the ReAct loop yourself.
The SDK owns:
  - calling the model
  - reading tool_calls
  - running your Python tools
  - feeding results back
  - stopping when the model gives a final answer

You only define:
  - instructions (system prompt)
  - tools (Python functions)
  - which model to use
  - the user message

COMPARE SIDE BY SIDE
--------------------
LangChain (src/agent.py):
    from langchain.agents import create_agent
    from langchain_core.tools import tool

    @tool
    def multiply(a, b): ...

    agent = create_agent(model, tools=[multiply])
    agent.invoke({"messages": [...]})

Agents SDK (this file):
    from agents import Agent, Runner, function_tool

    @function_tool
    def multiply(a, b): ...

    agent = Agent(name="...", tools=[multiply], model="...")
    Runner.run_sync(agent, "What is 15 * 8?")

GEMINI WITH AGENTS SDK (no OpenAI key)
--------------------------------------
Agents SDK talks the OpenAI API shape by default.
Gemini offers an *OpenAI-compatible* HTTP endpoint, so we point the SDK
client at Google:

  base_url = https://generativelanguage.googleapis.com/v1beta/openai/
  api_key  = your GOOGLE_API_KEY

Then model name is still e.g. gemini-3.8-flash.

Docs: https://openai.github.io/openai-agents-python/
=============================================================================
"""

from __future__ import annotations

from agents import (
    Agent,
    Runner,
    function_tool,
    set_default_openai_api,
    set_default_openai_client,
    set_tracing_disabled,
)
from openai import AsyncOpenAI
from rich.console import Console
from rich.panel import Panel

from src.config import model_name, require_api_key
from src.logutil import get_logger

console = Console()
log = get_logger("agents_sdk")

# Do not send traces to OpenAI for local learning demos.
set_tracing_disabled(True)

# Gemini's OpenAI-compatible endpoint (chat completions style).
GEMINI_OPENAI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"


# ---------------------------------------------------------------------------
# TOOLS - same math idea as tools.py, but decorated for the Agents SDK
# ---------------------------------------------------------------------------
# @function_tool  ~=  LangChain's @tool
# Docstring = what the model reads to decide WHEN to call the tool.


@function_tool
def add(a: float, b: float) -> float:
    """Add two numbers together."""
    log.info("[AGENTS SDK TOOL] add(%s, %s)", a, b)
    return a + b


@function_tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers together."""
    log.info("[AGENTS SDK TOOL] multiply(%s, %s)", a, b)
    return a * b


@function_tool
def divide(a: float, b: float) -> float | str:
    """Divide a by b. Returns an error string if b is zero."""
    log.info("[AGENTS SDK TOOL] divide(%s, %s)", a, b)
    if b == 0:
        return "Error: Cannot divide by zero"
    return a / b


def _configure_gemini_for_agents_sdk() -> str:
    """
    Wire Agents SDK -> Gemini OpenAI-compatible API.

    Returns the model id string to pass into Agent(model=...).
    """
    log.info("[AGENTS SDK] Step 1 - load Gemini API key")
    api_key = require_api_key()

    log.info("[AGENTS SDK] Step 2 - point SDK client at Gemini OpenAI-compatible URL")
    log.info("[AGENTS SDK] base_url=%s", GEMINI_OPENAI_BASE)
    client = AsyncOpenAI(api_key=api_key, base_url=GEMINI_OPENAI_BASE)

    # Tell the SDK to use THIS client for all model calls.
    set_default_openai_client(client)
    # Gemini's compatible endpoint speaks Chat Completions (not Responses API).
    set_default_openai_api("chat_completions")

    model = model_name()
    # Strip accidental "gemini/" prefix if someone copied a LiteLLM-style id.
    if model.startswith("gemini/"):
        model = model.split("/", 1)[1]
    log.info("[AGENTS SDK] model id for Agent(...): %s", model)
    return model


def build_agents_sdk_math_agent() -> Agent:
    """
    Build an Agents SDK Agent with Gemini + math tools.

      Agent = config object (name, instructions, model, tools)
      Runner = executes the loop when you call run_sync / run
    """
    model = _configure_gemini_for_agents_sdk()

    log.info("[AGENTS SDK] Step 3 - Agent(name, instructions, model, tools)")
    agent = Agent(
        name="MathTutor",
        instructions=(
            "You are a careful math tutor. "
            "Always use the add, multiply, and divide tools for arithmetic. "
            "Do not invent numbers. Be concise."
        ),
        model=model,
        tools=[add, multiply, divide],
    )
    log.info(
        "[AGENTS SDK] Agent ready: %s  tools=%s",
        agent.name,
        [t.name for t in agent.tools],
    )
    return agent


def run_agents_sdk(user_message: str, *, verbose: bool = True) -> str:
    """
    Run one user message through the Agents SDK.

    Runner.run_sync = the SDK's built-in loop (like our LangChain Agent.run):
      think -> maybe call tools -> observe -> ... -> final_output
    """
    if verbose:
        console.print(Panel(user_message, title="User (Agents SDK)", border_style="cyan"))

    log.info("[AGENTS SDK] Building agent...")
    agent = build_agents_sdk_math_agent()

    log.info("[AGENTS SDK] Runner.run_sync(agent, message)  <- SDK owns the loop")
    result = Runner.run_sync(agent, user_message)

    answer = str(result.final_output)
    log.info("[AGENTS SDK] final_output: %s", answer[:300])
    if verbose:
        console.print(Panel(answer, title="Final answer (Agents SDK)", border_style="green"))
    return answer
