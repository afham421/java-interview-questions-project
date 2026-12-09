"""
Lesson 10 - Manager agent + handoffs (OpenAI Agents SDK)

BIG IDEA
--------
One Manager routes work to specialists:

  User -> Manager -> (handoff) -> MathTutor   OR   CloudHelper

Manager = receptionist (decides WHO).
Specialists = experts (do the work with their own tools).

Run:
    python lessons/10_manager_handoffs.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_handoffs import run_manager
from src.logutil import get_logger

console = Console()
log = get_logger("lesson10")


def main() -> None:
    console.print(
        Panel(
            "Manager routes questions:\n"
            "  math  -> MathTutor (add / multiply / divide)\n"
            "  cloud -> CloudHelper (OCI demo compartments / VMs)\n\n"
            "Watch logs for: Manager -> MathTutor  or  Manager -> CloudHelper",
            title="Lesson 10 - Manager + Handoffs",
            border_style="magenta",
        )
    )

    log.info("[LESSON10] Example 1 - math (expect handoff to MathTutor)")
    run_manager("What is 15 multiplied by 8, then divided by 3?")

    console.print()
    log.info("[LESSON10] Example 2 - cloud (expect handoff to CloudHelper)")
    run_manager("In the demo OCI tenancy, what is the status of web-server-1?")

    console.print(
        "\n[dim]Compare:[/dim]\n"
        "  lesson 05 = YOU chained two LangChain agents in Python\n"
        "  lesson 10 = Manager uses SDK handoffs to pick the specialist"
    )


if __name__ == "__main__":
    main()
