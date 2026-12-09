"""
=============================================================================
MCP CLIENT — load tools FROM an MCP server into LangChain
=============================================================================

ROLE IN THE ARCHITECTURE
------------------------
                    ┌─────────────────┐
  Your question →   │  Gemini Agent   │
                    │  (LangChain)    │
                    └────────┬────────┘
                             │  uses tools
                             ▼
                    ┌─────────────────┐
                    │  MCP Client     │  ← THIS FILE
                    │  (adapter)      │
                    └────────┬────────┘
                             │  MCP protocol (stdio)
                             ▼
                    ┌─────────────────┐
                    │  MCP Server     │  ← src/mcp_math_server.py
                    │  add/mul/div    │
                    └─────────────────┘

KEY IDEA:
  Local @tool functions (tools.py) are "tools inside your app".
  MCP tools are "tools living in another process", discovered at runtime.

  Same agent code - different *source* of tools.

SERVERS IN THIS PROJECT
-----------------------
  math  -> src/mcp_math_server.py   (add / multiply / divide)
  oci   -> src/mcp_oci_server.py    (demo OCI cloud tools)

You can connect to ONE server or BOTH at the same time (MultiServerMCPClient).
=============================================================================
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient

from src.logutil import get_logger

log = get_logger("mcp")

ROOT = Path(__file__).resolve().parents[1]
MATH_SERVER = ROOT / "src" / "mcp_math_server.py"
OCI_SERVER = ROOT / "src" / "mcp_oci_server.py"


def _stdio_server(script: Path) -> dict:
    """Build one stdio MCP connection config for MultiServerMCPClient."""
    if not script.is_file():
        raise FileNotFoundError(f"MCP server script missing: {script}")
    return {
        "transport": "stdio",
        "command": sys.executable,  # same venv Python as this lesson
        "args": [str(script)],
    }


def _load_tools_from_connections(connections: dict, label: str) -> list:
    """
    Shared steps for any MCP server(s):
      1. Configure how to launch each server (stdio).
      2. Start process(es) and call MCP list_tools.
      3. Wrap as LangChain tools for create_agent.
    """
    log.info("[MCP] Loading tools from: %s", label)
    for name, cfg in connections.items():
        log.info("[MCP]   server=%s  script=%s", name, cfg.get("args", ["?"])[0])

    client = MultiServerMCPClient(connections)
    log.info("[MCP] Asking server(s) for tool list (async get_tools)...")
    tools = asyncio.run(client.get_tools())
    names = [getattr(t, "name", str(t)) for t in tools]
    log.info("[MCP] Received %s tool(s): %s", len(tools), names)
    return tools


def load_mcp_math_tools() -> list:
    """Start the math MCP server and return add/multiply/divide as LangChain tools."""
    return _load_tools_from_connections(
        {"math": _stdio_server(MATH_SERVER)},
        label="math MCP server",
    )


def load_mcp_oci_tools() -> list:
    """
    Start the DEMO OCI MCP server and return OCI-style tools.

    These are teaching tools (fake tenancy data). For REAL Oracle OCI:
      - Install/auth OCI CLI (~/.oci/config)
      - Point MultiServerMCPClient at:
            command: uvx
            args: [oracle.oci-cloud-mcp-server@latest]
      See: https://github.com/oracle/mcp
    """
    log.info("[MCP] OCI = Oracle Cloud Infrastructure")
    log.info("[MCP] Using DEMO oci server (no real cloud credentials required)")
    return _load_tools_from_connections(
        {"oci": _stdio_server(OCI_SERVER)},
        label="OCI demo MCP server",
    )


def load_mcp_math_and_oci_tools() -> list:
    """Connect to BOTH math + OCI demo servers in one client (multi-server MCP)."""
    log.info("[MCP] Multi-server mode: math + oci together")
    return _load_tools_from_connections(
        {
            "math": _stdio_server(MATH_SERVER),
            "oci": _stdio_server(OCI_SERVER),
        },
        label="math + OCI demo",
    )
