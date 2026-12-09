"""
=============================================================================
ORACLE AI VECTOR SEARCH  (learning demo)
=============================================================================

WHAT IS IT?
-----------
Oracle AI Vector Search = vector search *inside Oracle Database*
(Oracle Database 23ai / 26ai and related AI features).

You store document chunks as VECTOR columns, then find "nearest" rows
to a question embedding using VECTOR_DISTANCE (COSINE / EUCLIDEAN / DOT).

That is the database engine behind many Oracle RAG / Select AI patterns.

RAG PIPELINE (same idea everywhere)
-----------------------------------
  1) CHUNK   documents into small pieces
  2) EMBED   each chunk -> vector (list of floats)
  3) STORE   vectors in a table (Oracle: VECTOR type + index)
  4) QUERY   embed the user question
  5) SEARCH  top-k nearest vectors  <-- AI Vector Search
  6) ANSWER  LLM reads those chunks and replies

REAL ORACLE SQL (what you would run in a tenancy)
-------------------------------------------------
  -- table with a VECTOR column
  CREATE TABLE knowledge_chunks (
    id        NUMBER PRIMARY KEY,
    title     VARCHAR2(200),
    content   CLOB,
    embedding VECTOR(768, FLOAT32)   -- dimension depends on model
  );

  -- similarity search (COSINE distance: smaller = more similar)
  SELECT id, title, content,
         VECTOR_DISTANCE(embedding, :qvec, COSINE) AS dist
  FROM   knowledge_chunks
  ORDER BY dist
  FETCH FIRST 3 ROWS ONLY;

Oracle can also use vector indexes (e.g. HNSW / IVF) for speed at scale.

THIS DEMO
---------
We simulate the SAME steps in memory (no Oracle DB required):
  - embed chunks with Gemini embedding API (or a tiny local fallback)
  - cosine similarity search (stand-in for VECTOR_DISTANCE ... COSINE)
  - optional agent tool: vector_search(query) for RAG answers

When you have Oracle DB later:
  - replace InMemoryVectorStore with SQL using VECTOR_DISTANCE
  - keep the same RAG agent pattern

Docs:
  https://docs.oracle.com/en/database/oracle/oracle-database/23/vecse/
=============================================================================
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field

from agents import Agent, Runner, function_tool
from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import _configure_gemini_for_agents_sdk
from src.config import require_api_key
from src.logutil import get_logger

console = Console()
log = get_logger("vector_search")


# ---------------------------------------------------------------------------
# Demo knowledge corpus (would be rows in Oracle knowledge_chunks)
# ---------------------------------------------------------------------------

DEMO_DOCUMENTS = [
    {
        "id": 1,
        "title": "Return Policy",
        "content": (
            "Customers may return unused products within 30 days of delivery. "
            "Refunds are issued to the original payment method in 5-7 business days."
        ),
    },
    {
        "id": 2,
        "title": "Shipping SLAs",
        "content": (
            "Standard shipping arrives in 3-5 business days. "
            "Express shipping arrives in 1-2 business days inside Pakistan."
        ),
    },
    {
        "id": 3,
        "title": "OCI Autonomous Database",
        "content": (
            "Oracle Autonomous Database automates tuning, patching, and backups. "
            "It supports AI Vector Search for semantic similarity queries on VECTOR columns."
        ),
    },
    {
        "id": 4,
        "title": "Password Reset",
        "content": (
            "Employees reset SSO passwords at the identity portal. "
            "MFA enrollment is mandatory before accessing production OCI consoles."
        ),
    },
    {
        "id": 5,
        "title": "Warranty",
        "content": (
            "Electronics include a one-year limited warranty covering manufacturing defects. "
            "Physical damage and liquid damage are not covered."
        ),
    },
]


# ---------------------------------------------------------------------------
# Math helpers (stand-in for Oracle VECTOR_DISTANCE(..., COSINE))
# ---------------------------------------------------------------------------


def cosine_distance(a: list[float], b: list[float]) -> float:
    """
    Cosine *distance* = 1 - cosine_similarity.
    Matches Oracle VECTOR_DISTANCE(..., COSINE): smaller = closer.
    """
    if len(a) != len(b) or not a:
        raise ValueError("vectors must be same non-empty length")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 1.0
    similarity = dot / (na * nb)
    return 1.0 - similarity


_VOCAB: list[str] | None = None


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _build_vocab(documents: list[dict]) -> list[str]:
    vocab: set[str] = set()
    for doc in documents:
        vocab.update(_tokens(f"{doc['title']} {doc['content']}"))
    # stable order for reproducible vectors
    return sorted(vocab)


def _local_tf_embedding(text: str, vocab: list[str]) -> list[float]:
    """
    Simple term-frequency vector over a fixed vocabulary (no external API).

    Real Oracle AI Vector Search uses neural embeddings (e.g. via
    DBMS_VECTOR_CHAIN) — this demo only teaches distance + top-k retrieval.
    """
    counts: dict[str, float] = {}
    for tok in _tokens(text):
        counts[tok] = counts.get(tok, 0.0) + 1.0
    vec = [counts.get(term, 0.0) for term in vocab]
    n = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / n for v in vec]


def embed_text(text: str, vocab: list[str] | None = None) -> list[float]:
    """
    STEP: turn text into a vector.

    Real Oracle path often uses:
      - DBMS_VECTOR_CHAIN.UTL_TO_EMBEDDING inside the database
      - or an external model, then INSERT into a VECTOR column

    Demo: local TF vectors (fast, offline). Optional Gemini if VECTOR_EMBED_MODEL is set.
    """
    import os

    log.info("[VECTOR] embed_text (%s chars)", len(text))
    model = os.getenv("VECTOR_EMBED_MODEL", "").strip()
    if model:
        try:
            from google import genai

            api_key = require_api_key()
            client = genai.Client(api_key=api_key)
            result = client.models.embed_content(model=model, contents=text)
            emb = getattr(result, "embeddings", None) or getattr(result, "embedding", None)
            if emb is None and hasattr(result, "values"):
                values = list(result.values)
            elif isinstance(emb, list) and emb:
                first = emb[0]
                values = list(getattr(first, "values", first))
            elif hasattr(emb, "values"):
                values = list(emb.values)
            else:
                raise RuntimeError(f"Unexpected embed response: {type(result)}")
            log.info("[VECTOR] Gemini embedding model=%s dim=%s", model, len(values))
            return values
        except Exception as exc:  # noqa: BLE001
            log.warning("[VECTOR] Gemini embed failed (%s) - using local TF vectors", exc)

    global _VOCAB
    if vocab is not None:
        use_vocab = vocab
    else:
        if _VOCAB is None:
            _VOCAB = _build_vocab(DEMO_DOCUMENTS)
        use_vocab = _VOCAB
    values = _local_tf_embedding(text, use_vocab)
    log.info("[VECTOR] local TF embedding dim=%s", len(values))
    return values


# ---------------------------------------------------------------------------
# In-memory store simulating Oracle AI Vector Search
# ---------------------------------------------------------------------------


@dataclass
class ChunkRow:
    id: int
    title: str
    content: str
    embedding: list[float] = field(default_factory=list)


class InMemoryVectorStore:
    """
    Stand-in for an Oracle table with a VECTOR column + VECTOR_DISTANCE query.

    Real SQL roughly:
      SELECT ... ORDER BY VECTOR_DISTANCE(embedding, :q, COSINE)
      FETCH FIRST k ROWS ONLY;
    """

    def __init__(self) -> None:
        self.rows: list[ChunkRow] = []

    def ingest(self, documents: list[dict]) -> None:
        """STEP: chunk/store - here each doc is one chunk (for clarity)."""
        global _VOCAB
        log.info("[VECTOR] ingest %s documents -> embed + store", len(documents))
        _VOCAB = _build_vocab(documents)
        self.rows.clear()
        for doc in documents:
            emb = embed_text(f"{doc['title']}. {doc['content']}", vocab=_VOCAB)
            self.rows.append(
                ChunkRow(
                    id=int(doc["id"]),
                    title=str(doc["title"]),
                    content=str(doc["content"]),
                    embedding=emb,
                )
            )
            log.info("[VECTOR] stored id=%s title=%s dim=%s", doc["id"], doc["title"], len(emb))

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """STEP: AI Vector Search — nearest neighbors by cosine distance."""
        log.info("[VECTOR] search query=%r top_k=%s", query, top_k)
        qvec = embed_text(query)
        scored: list[tuple[float, ChunkRow]] = []
        for row in self.rows:
            # Align dims if fallback/API mix ever differs
            if len(row.embedding) != len(qvec):
                # re-embed row with same path length by padding/truncating safely
                dim = min(len(row.embedding), len(qvec))
                dist = cosine_distance(row.embedding[:dim], qvec[:dim])
            else:
                dist = cosine_distance(row.embedding, qvec)
            scored.append((dist, row))
        scored.sort(key=lambda t: t[0])
        hits = []
        for dist, row in scored[:top_k]:
            hits.append(
                {
                    "id": row.id,
                    "title": row.title,
                    "content": row.content,
                    "cosine_distance": round(dist, 4),
                    "note": "demo stand-in for VECTOR_DISTANCE(embedding, q, COSINE)",
                }
            )
            log.info("[VECTOR] hit id=%s dist=%s title=%s", row.id, round(dist, 4), row.title)
        return hits


# Module-level store so the agent tool can reuse one index
_STORE = InMemoryVectorStore()


def ensure_index_built() -> InMemoryVectorStore:
    if not _STORE.rows:
        _STORE.ingest(DEMO_DOCUMENTS)
    return _STORE


def oracle_sql_example() -> str:
    return """
-- Real Oracle AI Vector Search (illustrative)
SELECT id, title, content,
       VECTOR_DISTANCE(embedding, :query_vector, COSINE) AS dist
FROM   knowledge_chunks
ORDER BY dist
FETCH FIRST 3 ROWS ONLY;
""".strip()


# ---------------------------------------------------------------------------
# Agent tool + RAG agent (vector search -> grounded answer)
# ---------------------------------------------------------------------------


@function_tool
def vector_search(query: str, top_k: int = 3) -> str:
    """
    Oracle AI Vector Search style semantic search over the demo knowledge base.
    Use for policy / product / OCI questions. Returns top matching chunks.
    """
    store = ensure_index_built()
    hits = store.search(query, top_k=top_k)
    return json.dumps({"query": query, "hits": hits}, indent=2)


def build_rag_agent() -> Agent:
    """LLM + vector_search tool = simple RAG agent."""
    model = _configure_gemini_for_agents_sdk()
    return Agent(
        name="OracleVectorRagAgent",
        instructions=(
            "You answer using Oracle AI Vector Search style retrieval. "
            "ALWAYS call vector_search before answering factual questions. "
            "Cite chunk titles. Say this is a DEMO in-memory index "
            "(real Oracle uses VECTOR columns + VECTOR_DISTANCE)."
        ),
        model=model,
        tools=[vector_search],
    )


def run_vector_search_demo(question: str, *, verbose: bool = True) -> str:
    """
    Full demo path:
      1) build index (embed + store)
      2) show raw vector search hits
      3) ask RAG agent to answer using the tool
    """
    store = ensure_index_built()

    if verbose:
        console.print(Panel(oracle_sql_example(), title="Real Oracle SQL shape", border_style="blue"))
        console.print(Panel(question, title="User question", border_style="cyan"))

    log.info("[VECTOR] Raw similarity search (no LLM yet)")
    hits = store.search(question, top_k=3)
    if verbose:
        console.print(
            Panel(json.dumps(hits, indent=2), title="Top vector hits", border_style="magenta")
        )

    log.info("[VECTOR] RAG agent run (LLM + vector_search tool)")
    agent = build_rag_agent()
    result = Runner.run_sync(agent, question)
    answer = str(result.final_output)
    if verbose:
        console.print(Panel(answer, title="RAG answer", border_style="green"))
    return answer
