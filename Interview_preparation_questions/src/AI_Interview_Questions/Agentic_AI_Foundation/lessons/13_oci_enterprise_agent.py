"""
Lesson 13 - OCI Enterprise AI Agent (Generative AI Agents + ADK concepts)

WHAT THIS LESSON TEACHES
------------------------
Oracle's enterprise pattern:

  Your app  --ADK-->  Agent Endpoint on OCI
                         |-- LLM
                         |-- HOSTED tools (Knowledge Base / RAG, ...)
                         |-- asks you to run LOCAL @tool functions

We run an ADK-*shaped* demo locally (Gemini) so you learn the API:
  client = DemoAgentClient(...)
  agent  = DemoAgent(..., tools=[...])
  agent.setup()
  agent.run("...")

When you later create a real Agent Endpoint in OCI Console, swap in:
  from oci.addons.adk import Agent, AgentClient, tool

STEPS IN THIS DEMO
------------------
  STEP 1  Print architecture cheat-sheet
  STEP 2  Build DemoAgent (like ADK Agent)
  STEP 3  setup()  - sync tools/instructions (demo: wire Gemini)
  STEP 4  run()    - policy question -> KB search (hosted-style)
  STEP 5  run()    - employee + IT ticket (local tools)

Run:
    python lessons/13_oci_enterprise_agent.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console
from rich.panel import Panel

from src.logutil import get_logger
from src.oci_enterprise_agent import (
    build_enterprise_hr_it_agent,
    explain_architecture,
    run_enterprise_demo,
)

console = Console()
log = get_logger("lesson13")


def main() -> None:
    # STEP 1 — architecture
    console.print(
        Panel(
            explain_architecture(),
            title="Lesson 13 - OCI Enterprise AI Agent",
            border_style="blue",
        )
    )

    # Optional one-liner path (auto-picks real OCI if env configured)
    log.info("[LESSON13] Demo A - policy via hosted-style KB")
    run_enterprise_demo("What is our PTO policy?")

    console.print()

    log.info("[LESSON13] Demo B - directory + IT ticket via LOCAL tools")
    # Explicit ADK-shaped steps so logs show setup() then run()
    agent = build_enterprise_hr_it_agent()
    log.info("[LESSON13] STEP 3 calling setup() ...")
    agent.setup()
    log.info("[LESSON13] STEP 4-5 calling run() ...")
    agent.run(
        "Look up employee E100 and open an IT ticket because their laptop won't boot."
    )

    console.print(
        "\n[dim]Real OCI next steps:[/dim]\n"
        "  1. Console: create Knowledge Base (optional), Agent, Agent Endpoint\n"
        "  2. pip install oci && configure ~/.oci/config\n"
        "  3. Set OCI_AGENT_ENDPOINT_ID in .env\n"
        "  4. Re-run — code tries real ADK automatically\n"
        "  Docs: https://docs.oracle.com/en-us/iaas/Content/generative-ai-agents/adk/api-reference/quickstart.htm"
    )


if __name__ == "__main__":
    main()
