"""Lesson 04 — Chat history between turns (math tools).

Run:
    python lessons/04_memory_agent.py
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

    first = agent.run("Add 10 and 15.")
    # Pass LangChain message objects through to the next turn
    agent.run(
        "Take the previous result and multiply it by 2. What do you get?",
        history=first.messages,
    )
    print("\nNext: python lessons/05_multi_agent.py")


if __name__ == "__main__":
    main()
