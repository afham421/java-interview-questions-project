"""Lesson 01 — Talk to Gemini with LangChain (no tools yet).

Run from project root:
    python lessons/01_hello_llm.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from langchain_google_genai import ChatGoogleGenerativeAI
from rich.console import Console
from rich.panel import Panel

from src.config import model_name, require_api_key

console = Console()


def main() -> None:
    require_api_key()
    model = ChatGoogleGenerativeAI(model=model_name(), temperature=0)
    prompt = "In 3 bullet points, what makes an AI system 'agentic'?"

    console.print(Panel(prompt, title="Prompt", border_style="cyan"))
    response = model.invoke(prompt)
    console.print(Panel(response.content, title="LLM response", border_style="green"))
    console.print("\n[dim]Next: python lessons/02_single_tool.py[/dim]")


if __name__ == "__main__":
    main()
