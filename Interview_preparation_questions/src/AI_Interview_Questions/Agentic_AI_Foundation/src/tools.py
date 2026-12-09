"""Math tools for the LangChain agent — add, multiply, divide only."""

from __future__ import annotations

from langchain_core.tools import tool

from src.logutil import get_logger

log = get_logger("tools")


@tool
def add(a: float, b: float) -> float:
    """Add two numbers together."""
    log.info("[TOOL] add START  a=%s  b=%s", a, b)
    result = a + b
    log.info("[TOOL] add DONE   result=%s", result)
    return result


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers together."""
    log.info("[TOOL] multiply START  a=%s  b=%s", a, b)
    result = a * b
    log.info("[TOOL] multiply DONE   result=%s", result)
    return result


@tool
def divide(a: float, b: float) -> float | str:
    """Divide the first number by the second. Returns error if dividing by zero."""
    log.info("[TOOL] divide START  a=%s  b=%s", a, b)
    if b == 0:
        log.warning("[TOOL] divide ERROR  cannot divide by zero")
        return "Error: Cannot divide by zero"
    result = a / b
    log.info("[TOOL] divide DONE   result=%s", result)
    return result


def build_default_tools() -> list:
    log.info("[TOOLS] Building tool list: add, multiply, divide")
    return [add, multiply, divide]
