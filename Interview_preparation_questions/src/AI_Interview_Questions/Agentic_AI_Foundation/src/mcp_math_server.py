"""
=============================================================================
MCP SERVER  (Model Context Protocol) — learning demo
=============================================================================

WHAT IS MCP?
------------
MCP is a *standard plug* between AI apps and tools/data.

  Before MCP (what you already did in tools.py):
      Agent  →  directly calls your local @tool functions

  With MCP:
      Agent (MCP Client)  ←→  MCP Server  ←→  tools / APIs / databases

  Think of it like USB:
      - Your laptop = the Agent (client)
      - The USB device = the MCP Server
      - Ports/cables = the MCP protocol (stdio, http, …)
      - Buttons on the device = the tools (add, multiply, divide)

WHY USE AN MCP SERVER?
----------------------
1. Tools live in a *separate process* — reusable by Cursor, Claude Desktop,
   LangChain, etc. without rewriting them.
2. You can share one server with many agents.
3. Later you can swap math tools for GitHub, DB, calendar… same protocol.

HOW THIS FILE WORKS:
--------------------
1. We create a FastMCP server named "math".
2. We register 3 tools: add, multiply, divide.
3. When run as a script, it speaks MCP over *stdio*
   (standard input/output — LangChain will start this process and talk to it).

Run this server alone (optional, for curiosity):
    python src/mcp_math_server.py

Normally you do NOT run it yourself — the MCP *client* starts it for you.
=============================================================================
"""

from __future__ import annotations

import sys

# FastMCP = helper from the official MCP Python SDK.
# It turns normal Python functions into MCP "tools" with almost no boilerplate.
from mcp.server.fastmcp import FastMCP

# Create the server. The name "math" is how clients refer to this server.
mcp = FastMCP("math")


def _server_log(msg: str) -> None:
    # IMPORTANT: MCP stdio uses stdout for protocol messages.
    # Always log on stderr so you do not corrupt the MCP stream.
    print(msg, file=sys.stderr, flush=True)


@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers together. Use when the user asks to add / sum."""
    _server_log(f"[MCP SERVER] add({a}, {b})")
    return a + b


@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers. Use when the user asks to multiply / times."""
    _server_log(f"[MCP SERVER] multiply({a}, {b})")
    return a * b


@mcp.tool()
def divide(a: float, b: float) -> float | str:
    """Divide a by b. Returns an error string if b is zero."""
    _server_log(f"[MCP SERVER] divide({a}, {b})")
    if b == 0:
        return "Error: Cannot divide by zero"
    return a / b


if __name__ == "__main__":
    # transport="stdio" = talk through stdin/stdout (typical for local MCP).
    # The client process launches THIS script and exchanges JSON-RPC messages.
    mcp.run(transport="stdio")
