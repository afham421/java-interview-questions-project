"""
Lesson 08 - OCI MCP server (Oracle Cloud Infrastructure tools over MCP)

WHAT YOU LEARN
--------------
1. OCI = Oracle's cloud (VMs, compartments, regions, ...).
2. An OCI MCP server exposes cloud operations as MCP tools.
3. Your agent discovers those tools the same way as math MCP (lesson 07).

DEMO vs REAL
------------
This lesson uses src/mcp_oci_server.py (fake tenancy - no OCI login).

Real Oracle servers (need ~/.oci/config):
    uvx oracle.oci-cloud-mcp-server@latest
    https://github.com/oracle/mcp

ARCHITECTURE (same MCP idea as lesson 07)
-----------------------------------------
  You -> Gemini Agent -> MCP Client -> OCI MCP Server -> list VMs / compartments

Run:
    python lessons/08_oci_mcp.py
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
from src.mcp_client import load_mcp_oci_tools

console = Console()
log = get_logger("lesson08")


def main() -> None:
    console.print(
        Panel(
            "OCI = Oracle Cloud Infrastructure\n"
            "MCP server exposes cloud-style tools (demo data, no login).\n"
            "Agent will list compartments and check a VM status.",
            title="Lesson 08 - OCI MCP",
            border_style="blue",
        )
    )

    log.info("[LESSON08] Loading tools from OCI demo MCP server...")
    oci_tools = load_mcp_oci_tools()

    agent = Agent(
        tools=oci_tools,
        system_prompt=(
            "You are a cloud assistant for a DEMO OCI tenancy. "
            "Always use tools for facts. Be concise."
        ),
        verbose=True,
    )

    # Multi-step: overview -> compartments -> instance status (like a ReAct cloud agent)
    agent.run(
        "First explain what OCI MCP is using the overview tool. "
        "Then list compartments. "
        "Finally tell me the status of instance web-server-1."
    )

    console.print(
        "\n[dim]Next step in the real world: replace the demo server with "
        "oracle.oci-cloud-mcp-server and a real ~/.oci/config.[/dim]"
    )


if __name__ == "__main__":
    main()
