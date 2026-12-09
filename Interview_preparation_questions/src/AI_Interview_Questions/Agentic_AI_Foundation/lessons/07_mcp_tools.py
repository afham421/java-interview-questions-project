"""
Lesson 07 — Tools from an MCP server (not local @tool).

BIG IDEA
--------
Lessons 02–06 used tools defined inside this project (src/tools.py).

This lesson uses the *same* math operations, but they live in a separate
MCP server process (src/mcp_math_server.py). Your agent discovers them
over the MCP protocol.

Flow you will see in logs:
  1. MCP client starts mcp_math_server.py
  2. Client lists tools: add, multiply, divide
  3. create_agent gets those tools
  4. Gemini calls multiply / divide → MCP server executes them
  5. Final answer comes back

Run:
    python lessons/07_mcp_tools.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console
from rich.panel import Panel

from src.agent import Agent
from src.logutil import get_logger
from src.mcp_client import load_mcp_math_tools

console = Console()
log = get_logger("lesson07")


def main() -> None:
    console.print(
        Panel(
            "Local tools (tools.py)  vs  MCP tools (mcp_math_server.py)\n"
            "Same math — different place the tools live.",
            title="Lesson 07 — MCP",
            border_style="magenta",
        )
    )

    log.info("[LESSON07] Loading tools from MCP server…")
    mcp_tools = load_mcp_math_tools()

    # Pass MCP tools into the same Agent class you already know.
    agent = Agent(tools=mcp_tools, verbose=True)

    # Same style of question as the Oracle course / lesson 02
    agent.run("What is 15 multiplied by 8, then divided by 3?")

    console.print(
        "\n[dim]Compare with lesson 02 (local tools). "
        "The agent loop is the same — only the tool source changed.[/dim]"
    )


if __name__ == "__main__":
    main()
