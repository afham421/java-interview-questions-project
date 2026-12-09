"""Lesson 03 — Multi-step ReAct with math tools.

Run:
    python lessons/03_react_agent.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent import Agent


def main() -> None:
    agent = Agent(verbose=True)
    agent.run(
        "Compute step by step: first multiply 2 by 10, then add 5, then divide by 5. "
        "Show the final number."
    )
    print("\nNext: python lessons/04_memory_agent.py")


if __name__ == "__main__":
    main()
