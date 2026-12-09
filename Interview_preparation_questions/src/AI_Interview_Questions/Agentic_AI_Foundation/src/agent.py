"""LangChain ReAct agent with Gemini + math tools.

Tools can come from:
  A) local @tool functions  ->  src/tools.py           (default)
  B) math MCP server        ->  src/mcp_math_server.py (lesson 07)
  C) OCI MCP server (demo)  ->  src/mcp_oci_server.py  (lesson 08)

This file = LangChain path. For OpenAI Agents SDK (Oracle "Agent stack"):
  src/agents_sdk_demo.py     + lessons/09_agents_sdk.py
  src/agents_sdk_handoffs.py + lessons/10_manager_handoffs.py  (Manager + handoffs)
  src/agents_sdk_safety.py   + lessons/11_guardrails_tracing.py (Guardrails + tracing)
  src/customer_support_agent.py + lessons/12_customer_support.py (Support desk)
  src/oci_enterprise_agent.py + lessons/13_oci_enterprise_agent.py (OCI Enterprise / ADK)
  src/oracle_ai_vector_search.py + lessons/14_oracle_ai_vector_search.py (AI Vector Search / RAG)
  src/private_agent_factory.py + lessons/15_private_agent_factory.py (Private Agent Factory)

MCP = Model Context Protocol: agent (client) discovers/calls tools in another process.
OCI = Oracle Cloud Infrastructure: Oracle's cloud; OCI MCP exposes cloud ops as tools.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from rich.console import Console
from rich.panel import Panel

from src.config import model_name, require_api_key
from src.logutil import get_logger
from src.tools import build_default_tools

console = Console()
log = get_logger("agent")


def _text_from_content(content: Any) -> str:
    """Normalize Gemini/LangChain content (str or list of blocks) to plain text."""
    log.info("[PARSE] Converting model content -> plain text")
    if content is None:
        log.info("[PARSE] content is None -> empty string")
        return ""
    if isinstance(content, str):
        log.info("[PARSE] content is already a string")
        return content
    if isinstance(content, list):
        log.info("[PARSE] content is a list of %s blocks", len(content))
        parts: list[str] = []
        for i, block in enumerate(content):
            if isinstance(block, str):
                parts.append(block)
                log.info("[PARSE] block[%s] = string", i)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
                log.info("[PARSE] block[%s] = dict text", i)
            else:
                text = getattr(block, "text", None)
                if text:
                    parts.append(str(text))
                    log.info("[PARSE] block[%s] = object.text", i)
        joined = "\n".join(p for p in parts if p).strip()
        log.info("[PARSE] joined text length=%s", len(joined))
        return joined
    log.info("[PARSE] content type=%s -> str()", type(content).__name__)
    return str(content)


@dataclass
class AgentResult:
    answer: str
    messages: list[Any] = field(default_factory=list)
    steps: int = 0


class Agent:
    def __init__(
        self,
        tools: list | None = None,
        *,
        system_prompt: str | None = None,
        max_steps: int = 8,
        verbose: bool = True,
    ) -> None:
        log.info("=" * 60)
        log.info("[INIT] Creating Agent")
        log.info("[INIT] Step 1/5 - load API key from .env")
        require_api_key()

        log.info("[INIT] Step 2/5 - create Gemini chat model")
        model = model_name()
        self.model = ChatGoogleGenerativeAI(model=model, temperature=0)
        log.info("[INIT] Gemini model ready: %s (temperature=0)", model)

        log.info("[INIT] Step 3/5 - attach tools")
        # tools=None  -> local @tool list (tools.py)
        # tools=[...] -> e.g. MCP tools from load_mcp_math_tools()
        # Agent does not care WHERE tools came from - only that they are LangChain tools.
        if tools is None:
            log.info("[INIT] tool source: LOCAL (src/tools.py @tool)")
            self.tools = build_default_tools()
        else:
            log.info("[INIT] tool source: PROVIDED (e.g. MCP server via mcp_client)")
            self.tools = tools
        tool_names = [getattr(t, "name", str(t)) for t in self.tools]
        log.info("[INIT] Tools attached: %s", tool_names)

        self.verbose = verbose
        self.max_steps = max_steps
        log.info("[INIT] verbose=%s  max_steps=%s", verbose, max_steps)

        log.info("[INIT] Step 4/5 - build kwargs for create_agent")
        kwargs: dict[str, Any] = {"model": self.model, "tools": self.tools}
        if system_prompt:
            kwargs["system_prompt"] = system_prompt
            log.info("[INIT] system_prompt set (%s chars)", len(system_prompt))
        else:
            log.info("[INIT] no custom system_prompt")

        log.info("[INIT] Step 5/5 - create_agent(model, tools)  <- LangChain ReAct loop")
        self.agent = create_agent(**kwargs)
        log.info("[INIT] Agent ready")
        log.info("=" * 60)

    def run(self, user_message: str, history: list | None = None) -> AgentResult:
        log.info("-" * 60)
        log.info("[RUN] Step 1/6 - received user message")
        log.info("[RUN] message: %s", user_message)

        if self.verbose:
            console.print(Panel(user_message, title="User", border_style="cyan"))

        log.info("[RUN] Step 2/6 - build messages list")
        messages: list[dict[str, Any]] = []
        if history:
            log.info("[RUN] appending history (%s prior messages)", len(history))
            messages.extend(history)
        else:
            log.info("[RUN] no history")
        messages.append({"role": "user", "content": user_message})
        log.info("[RUN] total messages to send: %s", len(messages))

        # MCP tools from langchain-mcp-adapters are *async-only*.
        # Local @tool functions work with both invoke and ainvoke.
        # So we always use ainvoke (via asyncio.run) to support MCP + local.
        log.info("[RUN] Step 3/6 - agent.ainvoke(...)  (Gemini thinks + may call tools)")
        log.info("[RUN] tip: ainvoke is required for MCP tools (they are async)")
        result = asyncio.run(self.agent.ainvoke({"messages": messages}))
        log.info("[RUN] ainvoke finished")

        log.info("[RUN] Step 4/6 - read messages returned by the agent")
        out_messages = result.get("messages", [])
        log.info("[RUN] agent returned %s messages", len(out_messages))

        answer = ""
        tool_steps = 0
        log.info("[RUN] Step 5/6 - walk each message to show the flow")

        for i, msg in enumerate(out_messages):
            msg_type = getattr(msg, "type", None) or msg.__class__.__name__
            content = getattr(msg, "content", "")
            log.info("[RUN] message[%s] type=%s", i, msg_type)

            if msg_type == "ai" or "AIMessage" in str(type(msg)):
                tool_calls = getattr(msg, "tool_calls", None) or []
                if tool_calls:
                    log.info("[RUN] Gemini requested %s tool call(s)", len(tool_calls))
                    if self.verbose:
                        for tc in tool_calls:
                            name = tc.get("name", "?")
                            args = tc.get("args", {})
                            log.info("[RUN]   -> tool_call %s(%s)", name, args)
                            console.print(
                                Panel(
                                    f"[bold]{name}[/bold]({args})",
                                    title="Tool call",
                                    border_style="yellow",
                                )
                            )
                            tool_steps += 1
                text = _text_from_content(content)
                if text and not tool_calls:
                    log.info("[RUN] Gemini final text (no more tools): %s", text[:200])
                    answer = text
                elif text and tool_calls:
                    log.info("[RUN] Gemini also wrote text while calling tools: %s", text[:120])

            elif msg_type == "tool" or "ToolMessage" in str(type(msg)):
                log.info("[RUN] tool result received: %s", content)
                if self.verbose:
                    console.print(
                        Panel(str(content), title="Tool result", border_style="magenta")
                    )
            elif msg_type == "human" or "HumanMessage" in str(type(msg)):
                log.info("[RUN] human/user message in history")
            else:
                log.info("[RUN] other message type=%s", msg_type)

        if not answer and out_messages:
            log.info("[RUN] no dedicated final text found - using last message")
            last = out_messages[-1]
            answer = _text_from_content(getattr(last, "content", last))

        log.info("[RUN] Step 6/6 - done  answer=%s  tool_steps=%s", answer[:200], tool_steps)
        if self.verbose:
            console.print(Panel(answer, title="Final answer", border_style="green"))

        log.info("-" * 60)
        return AgentResult(answer=answer, messages=out_messages, steps=tool_steps)
