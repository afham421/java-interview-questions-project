"""
Lesson 09 - OpenAI Agents SDK (Oracle course "Agent stack")

BIG IDEA
--------
Until now you used LangChain's create_agent.

This lesson uses the OpenAI Agents SDK instead:
  Agent + Runner + @function_tool

Same math problem as lesson 02 / 07 - different framework.

Mental model:
  LangChain     = one popular agent framework
  Agents SDK    = another (lighter) agent framework from OpenAI
  Oracle course = teaches BOTH so you recognize the pattern anywhere

We still use YOUR Gemini key via LiteLLM (no OpenAI key required).

Run:
    python lessons/09_agents_sdk.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import run_agents_sdk
from src.logutil import get_logger

console = Console()
log = get_logger("lesson09")


def main() -> None:
    console.print(
        Panel(
            "LangChain (lessons 02-08)  vs  OpenAI Agents SDK (this lesson)\n"
            "Same goal: Gemini + add/multiply/divide + agent loop.\n"
            "Different API: Agent + Runner.run_sync + @function_tool",
            title="Lesson 09 - Agents SDK",
            border_style="yellow",
        )
    )

    log.info("[LESSON09] Running Agents SDK demo...")
    run_agents_sdk("What is 15 multiplied by 8, then divided by 3?")

    console.print(
        "\n[dim]Compare with:[/dim]\n"
        "  python lessons/02_single_tool.py   # LangChain local tools\n"
        "  python lessons/07_mcp_tools.py     # LangChain + MCP\n"
        "  python lessons/09_agents_sdk.py    # OpenAI Agents SDK (this)"
    )


if __name__ == "__main__":
    main()
