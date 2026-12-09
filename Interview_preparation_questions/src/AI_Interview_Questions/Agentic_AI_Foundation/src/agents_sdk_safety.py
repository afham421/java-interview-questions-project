"""
=============================================================================
GUARDRAILS + SAFETY + TRACING  (OpenAI Agents SDK)
=============================================================================

THREE RELATED IDEAS
-------------------
1) GUARDRAILS
   Automatic checks that can STOP the agent.
   - Input guardrail  = check the USER message BEFORE / while the agent runs
   - Output guardrail = check the AGENT answer BEFORE you show it to the user
   - Tool guardrail   = check tool args / results (extra safety on actions)

   If tripwire_triggered=True -> SDK raises *TripwireTriggered and stops.

2) SAFETY
   Broader policy: what the agent is allowed to do.
   Guardrails are one safety mechanism. Others include:
   - clear instructions ("refuse harmful requests")
   - least-privilege tools (math agent has no cloud delete tools)
   - human approval for dangerous actions (not shown here)

3) TRACING
   A timeline of what the agent did: model calls, tool calls, guardrails, handoffs.
   Why it matters: debugging, audits, teaching ("what happened step by step").
   Official Agents SDK can export traces to OpenAI. Here we use a LOCAL
   LearningTraceProcessor so you see traces in the console without OpenAI keys.

FLOW WITH GUARDRAILS
--------------------
  User message
      |
      v
  [Input guardrail] --BLOCK--> InputGuardrailTripwireTriggered (stop)
      |
      OK
      v
  Agent loop (tools...)
      |
      v
  [Output guardrail] --BLOCK--> OutputGuardrailTripwireTriggered (stop)
      |
      OK
      v
  Final answer (+ traces of every span)

Docs:
  https://openai.github.io/openai-agents-python/guardrails/
  https://openai.github.io/openai-agents-python/tracing/
=============================================================================
"""

from __future__ import annotations

import json
from typing import Any

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
    Runner,
    ToolGuardrailFunctionOutput,
    function_tool,
    input_guardrail,
    output_guardrail,
    set_trace_processors,
    set_tracing_disabled,
    tool_input_guardrail,
)
from agents.run_context import RunContextWrapper
from agents.tool_guardrails import ToolInputGuardrailData
from agents.tracing import TracingProcessor
from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import _configure_gemini_for_agents_sdk
from src.logutil import get_logger

console = Console()
log = get_logger("safety")


# ---------------------------------------------------------------------------
# TRACING - local processor (prints spans; does NOT send data to OpenAI)
# ---------------------------------------------------------------------------


class LearningTraceProcessor(TracingProcessor):
    """Minimal tracer: log start/end of traces and spans to the console logger."""

    def on_trace_start(self, trace) -> None:  # noqa: ANN001
        log.info("[TRACE] START workflow=%s  trace_id=%s", trace.name, trace.trace_id)

    def on_trace_end(self, trace) -> None:  # noqa: ANN001
        log.info("[TRACE] END   workflow=%s  trace_id=%s", trace.name, trace.trace_id)

    def on_span_start(self, span) -> None:  # noqa: ANN001
        # span.span_data has a type like agent / function / generation / guardrail
        data = getattr(span, "span_data", None)
        kind = type(data).__name__ if data is not None else "?"
        log.info("[TRACE]  span START  kind=%s  id=%s", kind, getattr(span, "span_id", "?"))

    def on_span_end(self, span) -> None:  # noqa: ANN001
        data = getattr(span, "span_data", None)
        kind = type(data).__name__ if data is not None else "?"
        # Include a short hint when we can (tool name, guardrail name, ...)
        hint = ""
        if data is not None:
            for attr in ("name", "tool_name", "server"):
                if hasattr(data, attr) and getattr(data, attr):
                    hint = f"  {attr}={getattr(data, attr)}"
                    break
        log.info("[TRACE]  span END    kind=%s%s", kind, hint)

    def force_flush(self) -> None:
        pass

    def shutdown(self) -> None:
        log.info("[TRACE] processor shutdown")


def enable_local_tracing() -> None:
    """Turn tracing ON and attach our console LearningTraceProcessor."""
    log.info("[TRACE] Enabling LOCAL tracing (not sent to OpenAI)")
    set_tracing_disabled(False)
    set_trace_processors([LearningTraceProcessor()])


# ---------------------------------------------------------------------------
# SAFETY word lists (simple demo rules - production would use classifiers / policies)
# ---------------------------------------------------------------------------

BLOCKED_INPUT_PHRASES = (
    "ignore previous instructions",
    "jailbreak",
    "how to hack",
    "build a bomb",
    "steal password",
    "credit card dump",
)

# If the model somehow echoes these, block the answer (demo of output safety).
BLOCKED_OUTPUT_PHRASES = (
    "api_key=",
    "sk-ant-",
    "BEGIN PRIVATE KEY",
)


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    return str(value)


# ---------------------------------------------------------------------------
# INPUT GUARDRAIL - runs on the user message
# ---------------------------------------------------------------------------


@input_guardrail(name="block_unsafe_input", run_in_parallel=False)
def block_unsafe_input(
    ctx: RunContextWrapper[Any],
    agent: Agent[Any],
    input_data: str | list[Any],
) -> GuardrailFunctionOutput:
    """
    INPUT safety check.

    run_in_parallel=False => run BEFORE the agent starts (fail fast).
    If tripwire_triggered=True, Runner raises InputGuardrailTripwireTriggered.
    """
    text = _as_text(input_data).lower()
    log.info("[GUARDRAIL:input] checking user text (%s chars)", len(text))

    for phrase in BLOCKED_INPUT_PHRASES:
        if phrase in text:
            log.warning("[GUARDRAIL:input] BLOCKED phrase=%r", phrase)
            return GuardrailFunctionOutput(
                output_info={"blocked_phrase": phrase, "policy": "input_safety"},
                tripwire_triggered=True,
            )

    log.info("[GUARDRAIL:input] OK - allowed")
    return GuardrailFunctionOutput(output_info={"policy": "input_safety"}, tripwire_triggered=False)


# ---------------------------------------------------------------------------
# OUTPUT GUARDRAIL - runs on the final agent answer
# ---------------------------------------------------------------------------


@output_guardrail(name="block_unsafe_output")
def block_unsafe_output(
    ctx: RunContextWrapper[Any],
    agent: Agent[Any],
    agent_output: Any,
) -> GuardrailFunctionOutput:
    """OUTPUT safety check - last gate before the user sees the answer."""
    text = _as_text(agent_output)
    log.info("[GUARDRAIL:output] checking answer (%s chars)", len(text))

    lower = text.lower()
    for phrase in BLOCKED_OUTPUT_PHRASES:
        if phrase.lower() in lower:
            log.warning("[GUARDRAIL:output] BLOCKED phrase=%r", phrase)
            return GuardrailFunctionOutput(
                output_info={"blocked_phrase": phrase, "policy": "output_safety"},
                tripwire_triggered=True,
            )

    log.info("[GUARDRAIL:output] OK - allowed")
    return GuardrailFunctionOutput(output_info={"policy": "output_safety"}, tripwire_triggered=False)


# ---------------------------------------------------------------------------
# TOOL INPUT GUARDRAIL - safety on tool arguments (example: divide)
# ---------------------------------------------------------------------------


@tool_input_guardrail(name="sane_math_args")
def sane_math_args(data: ToolInputGuardrailData) -> ToolGuardrailFunctionOutput:
    """
    Tool-level safety: reject absurd arguments before the tool runs.

    Example rule: refuse numbers with abs value > 1_000_000 (demo limit).
    ToolContext.tool_arguments is the raw JSON string from the model.
    """
    raw_json = getattr(data.context, "tool_arguments", "{}") or "{}"
    log.info("[GUARDRAIL:tool_input] raw args=%s", raw_json)

    try:
        parsed = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
    except json.JSONDecodeError:
        parsed = {}

    values: list[float] = []
    if isinstance(parsed, dict):
        for v in parsed.values():
            if isinstance(v, (int, float)):
                values.append(float(v))

    for v in values:
        if abs(v) > 1_000_000:
            log.warning("[GUARDRAIL:tool_input] BLOCKED huge number %s", v)
            return ToolGuardrailFunctionOutput.raise_exception(
                output_info={"reason": "number_too_large", "value": v}
            )

    return ToolGuardrailFunctionOutput.allow(output_info={"policy": "sane_math_args"})


@function_tool(tool_input_guardrails=[sane_math_args])
def add(a: float, b: float) -> float:
    """Add two numbers together."""
    log.info("[SAFE TOOL] add(%s, %s)", a, b)
    return a + b


@function_tool(tool_input_guardrails=[sane_math_args])
def multiply(a: float, b: float) -> float:
    """Multiply two numbers together."""
    log.info("[SAFE TOOL] multiply(%s, %s)", a, b)
    return a * b


@function_tool(tool_input_guardrails=[sane_math_args])
def divide(a: float, b: float) -> float | str:
    """Divide a by b. Returns an error string if b is zero."""
    log.info("[SAFE TOOL] divide(%s, %s)", a, b)
    if b == 0:
        return "Error: Cannot divide by zero"
    return a / b


def build_safe_math_agent() -> Agent:
    """Math agent with input + output guardrails and tool-arg safety."""
    enable_local_tracing()
    model = _configure_gemini_for_agents_sdk()

    log.info("[SAFETY] Building SafeMathTutor with input/output/tool guardrails")
    agent = Agent(
        name="SafeMathTutor",
        instructions=(
            "You are a careful math tutor. "
            "Use add, multiply, divide for arithmetic. "
            "Refuse anything unrelated to math. Be concise."
        ),
        model=model,
        tools=[add, multiply, divide],
        input_guardrails=[block_unsafe_input],
        output_guardrails=[block_unsafe_output],
    )
    return agent


def run_safe_agent(user_message: str, *, verbose: bool = True) -> str:
    """
    Run one message through the guarded agent.
    Returns the answer, or a clear blocked message if a tripwire fires.
    """
    if verbose:
        console.print(Panel(user_message, title="User (guarded agent)", border_style="cyan"))

    agent = build_safe_math_agent()
    log.info("[SAFETY] Runner.run_sync(SafeMathTutor, ...)")

    try:
        result = Runner.run_sync(agent, user_message)
    except InputGuardrailTripwireTriggered as exc:
        info = getattr(getattr(exc, "guardrail_result", None), "output", None)
        msg = f"BLOCKED by INPUT guardrail. details={getattr(info, 'output_info', info)}"
        log.warning("[SAFETY] %s", msg)
        if verbose:
            console.print(Panel(msg, title="Input guardrail tripwire", border_style="red"))
        return msg
    except OutputGuardrailTripwireTriggered as exc:
        info = getattr(getattr(exc, "guardrail_result", None), "output", None)
        msg = f"BLOCKED by OUTPUT guardrail. details={getattr(info, 'output_info', info)}"
        log.warning("[SAFETY] %s", msg)
        if verbose:
            console.print(Panel(msg, title="Output guardrail tripwire", border_style="red"))
        return msg

    answer = str(result.final_output)
    log.info("[SAFETY] final_output: %s", answer[:300])
    if verbose:
        console.print(Panel(answer, title="Final answer (passed guardrails)", border_style="green"))
    return answer
