"""Lesson 06 — Interactive LangChain agent chat.

Run:
    python lessons/06_chat_cli.py
Type 'quit' to exit.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console

from src.agent import Agent

console = Console()


def main() -> None:
    agent = Agent(verbose=True)
    history: list = []
    console.print("[bold]Agentic chat[/bold] — tools: add, multiply, divide")
    console.print("Type [cyan]quit[/cyan] to exit.\n")

    while True:
        try:
            user = console.input("[bold cyan]you>[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\nBye.")
            break
        if not user:
            continue
        if user.lower() in {"quit", "exit", "q"}:
            console.print("Bye.")
            break

        result = agent.run(user, history=history or None)
        history = list(result.messages)


if __name__ == "__main__":
    main()
