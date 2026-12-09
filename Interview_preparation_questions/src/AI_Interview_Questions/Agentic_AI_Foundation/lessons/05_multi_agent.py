"""Lesson 05 — Two agents handoff (Calculator → Explainer).

Run:
    python lessons/05_multi_agent.py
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
from src.tools import build_default_tools

console = Console()


def main() -> None:
    calculator = Agent(
        tools=build_default_tools(),
        system_prompt="You are a calculator. Use tools. Reply with only the final number.",
        verbose=True,
    )
    explainer = Agent(
        tools=[],
        system_prompt="Explain the number in one beginner-friendly sentence. No tools.",
        verbose=True,
    )

    problem = "What is (12 * 3) + (100 / 4)?"
    console.print(Panel(f"Problem: {problem}", title="Multi-agent demo", border_style="magenta"))

    result = calculator.run(problem)
    brief = explainer.run(
        "Explain this calculation result for a beginner:\n\n" + result.answer
    )
    console.print(Panel(brief.answer, title="Explainer", border_style="green"))
    print("\nDone.")


if __name__ == "__main__":
    main()
