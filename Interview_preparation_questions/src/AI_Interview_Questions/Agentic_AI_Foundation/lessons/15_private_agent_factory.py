"""
Lesson 15 - Private Agent Factory

BIG IDEA
--------
One factory, many PRIVATE agents:

  factory.create("support", "acme")
  factory.create("support", "globex")

Same agent *kind*, different tenant data (tools cannot see the other tenant).

Steps you'll see:
  1) Register blueprints (support, hr)
  2) create(kind, tenant_id) -> private Agent
  3) Ask Acme about ORD-A1  -> works
  4) Ask Globex about ORD-A1 -> not found (private isolation)
  5) Ask Globex about ORD-G9 -> works

Run:
    python lessons/15_private_agent_factory.py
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
from src.private_agent_factory import build_default_factory, run_private_agent

console = Console()
log = get_logger("lesson15")


def main() -> None:
    factory = build_default_factory()
    console.print(
        Panel(
            "Private Agent Factory\n\n"
            f"Kinds: {factory.list_kinds()}\n"
            f"Support tenants: {factory.list_tenants('support')}\n"
            f"HR tenants: {factory.list_tenants('hr')}\n\n"
            "Isolation demo: Acme orders are invisible to Globex agent.",
            title="Lesson 15 - Private Agent Factory",
            border_style="magenta",
        )
    )

    log.info("[LESSON15] Acme support - should find ORD-A1")
    run_private_agent(
        "support",
        "acme",
        "What is the status of order ORD-A1?",
        factory=factory,
    )

    console.print()

    log.info("[LESSON15] Globex support - ORD-A1 should NOT exist here")
    run_private_agent(
        "support",
        "globex",
        "What is the status of order ORD-A1?",
        factory=factory,
    )

    console.print()

    log.info("[LESSON15] Globex support - ORD-G9 should work")
    run_private_agent(
        "support",
        "globex",
        "What is the status of order ORD-G9?",
        factory=factory,
    )

    console.print()

    log.info("[LESSON15] Acme HR - private employee lookup")
    run_private_agent(
        "hr",
        "acme",
        "Look up employee E-ACME-1 and tell me their role and PTO days.",
        factory=factory,
    )

    console.print(
        "\n[dim]Factory pattern: blueprint + tenant_id -> private agent. "
        "In OCI, map tenants to separate endpoints / KBs / tool credentials.[/dim]"
    )


if __name__ == "__main__":
    main()
