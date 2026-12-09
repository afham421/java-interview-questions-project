"""
Lesson 14 - Oracle AI Vector Search (RAG with vectors)

BIG IDEA
--------
Oracle AI Vector Search finds documents by *meaning*, not only keywords.

Steps you will see in logs:
  1) EMBED   each knowledge chunk -> vector
  2) STORE   vectors in an in-memory table (stand-in for Oracle VECTOR column)
  3) SEARCH  embed the question + cosine distance (stand-in for VECTOR_DISTANCE)
  4) ANSWER  agent calls vector_search tool, then writes a grounded reply

Real Oracle Database uses:
  VECTOR columns + VECTOR_DISTANCE(... COSINE) + optional vector indexes.

Run:
    python lessons/14_oracle_ai_vector_search.py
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
from src.oracle_ai_vector_search import run_vector_search_demo

console = Console()
log = get_logger("lesson14")


def main() -> None:
    console.print(
        Panel(
            "Oracle AI Vector Search demo\n\n"
            "In-memory index  ~=  Oracle table with VECTOR column\n"
            "cosine_distance  ~=  VECTOR_DISTANCE(embedding, q, COSINE)\n"
            "RAG agent        =  LLM + vector_search tool",
            title="Lesson 14 - Oracle AI Vector Search",
            border_style="cyan",
        )
    )

    log.info("[LESSON14] Question 1 - returns policy (semantic match)")
    run_vector_search_demo("How long do I have to send a product back for a refund?")

    console.print()

    log.info("[LESSON14] Question 2 - OCI / database (semantic match)")
    run_vector_search_demo("Does Autonomous Database support vector similarity search?")

    console.print(
        "\n[dim]Next on a real DB: CREATE TABLE ... embedding VECTOR(...); "
        "then ORDER BY VECTOR_DISTANCE(...).[/dim]\n"
        "[dim]Docs: https://docs.oracle.com/en/database/oracle/oracle-database/23/vecse/[/dim]"
    )


if __name__ == "__main__":
    main()
