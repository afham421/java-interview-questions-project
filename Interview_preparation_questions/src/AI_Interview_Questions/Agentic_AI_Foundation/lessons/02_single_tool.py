"""Lesson 02 — LangChain tool call (add / multiply / divide).

Matches the Oracle course pattern:
  create_agent(model, tools) → agent.invoke(...)

Run:
    python lessons/02_single_tool.py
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
    # Same style of question as the course slide
    agent.run("What is 15 multiplied by 8, then divided by 3?")
    print("\nNext: python lessons/03_react_agent.py")


if __name__ == "__main__":
    main()
