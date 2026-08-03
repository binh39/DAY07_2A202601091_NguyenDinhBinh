"""Reproducible VinUni Library retrieval benchmark for the F1 corpus."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from ingest import build_knowledge_base, load_documents
from src.agent import KnowledgeBaseAgent
from src.chunking import (
    ChunkingStrategyComparator,
    FixedSizeChunker,
    HeadingAwareChunker,
    RecursiveChunker,
    SentenceChunker,
)
from src.embeddings import (
    LOCAL_EMBEDDING_MODEL,
    LexicalHashEmbedder,
    LocalEmbedder,
    _mock_embed,
)


DATA_DIR = Path("data/vinuni_library")
OUTPUT_PATH = Path("report/benchmark_results.json")

BENCHMARKS = [
    {
        "id": 1,
        "query": "For undergraduate students, how many items can be borrowed, for how long, and how many renewals are allowed?",
        "gold_answer": "Undergraduates may borrow 3 items for 2 weeks and renew once (for 1 week).",
        "expected": ["3", "2 weeks", "once"],
        "metadata_filter": {"audience": "student"},
        "gold_doc": "undergraduate-library-services",
    },
    {
        "id": 2,
        "query": "What are the room booking limits: hours per session, sessions per day and per week, and how far in advance?",
        "gold_answer": "A room can be booked the same day or up to 1 week ahead, for at most 2 hours per session, 2 sessions per day and 4 sessions per week.",
        "expected": ["1 week", "2 hours", "2 session", "4 session"],
        "metadata_filter": None,
        "gold_doc": "library-room-booking",
    },
    {
        "id": 3,
        "query": "For how many days are requested library items held for pickup?",
        "gold_answer": "A requested item is held for 2 days; otherwise the request is cancelled.",
        "expected": ["held for 2 days"],
        "metadata_filter": {"audience": "student"},
        "gold_doc": "undergraduate-library-services",
    },
    {
        "id": 4,
        "query": "What happens when borrowed library equipment is overdue for more than five days?",
        "gold_answer": "It is considered lost and the borrower must pay for a replacement.",
        "expected": ["more than 5 days", "considered lost", "replacement"],
        "metadata_filter": None,
        "gold_doc": "library-access-services-policy",
    },
    {
        "id": 5,
        "query": "How should faculty place materials on Course Reserve, and how early should they submit the request?",
        "gold_answer": "Faculty use the Library's reserve request form and submit it at least 8 weeks before the course.",
        "expected": ["reserve request form", "at least 8 weeks"],
        "metadata_filter": None,
        "gold_doc": "library-course-reserve",
    },
]


def select_embedder(provider: str):
    if provider == "local":
        return LocalEmbedder(LOCAL_EMBEDDING_MODEL), LOCAL_EMBEDDING_MODEL
    if provider == "lexical":
        embedder = LexicalHashEmbedder()
        return embedder, embedder._backend_name
    return _mock_embed, "mock embeddings fallback"


def normalized(text: str) -> str:
    value = text.lower().replace("05 days", "5 days")
    for word, digit in {
        "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8",
    }.items():
        value = re.sub(rf"\b{word}\b", digit, value)
    return " ".join(value.split())


def has_expected(text: str, expected: list[str]) -> bool:
    haystack = normalized(text)
    return all(normalized(fragment) in haystack for fragment in expected)


def evidence_answer(_query: str, results: list[dict]) -> str:
    """Return the top retrieved chunk verbatim, normalized and source-cited."""
    if not results:
        return "Insufficient retrieved evidence."
    # The top chunk is returned extractively and cited. This deliberately trades
    # fluency for auditability in an offline lab with no generative-model key.
    return " ".join(results[0]["content"].split()) + " [1]"


def extractive_llm(prompt: str) -> str:
    """Offline, grounded answerer used because the lab must run without an API key."""
    question_match = re.search(r"Question:\s*(.*?)\nAnswer:", prompt, re.DOTALL)
    context_match = re.search(r"Context:\s*(.*?)\n\nQuestion:", prompt, re.DOTALL)
    if not question_match or not context_match:
        return "Insufficient retrieved evidence."
    result_blocks = re.split(r"\n\n(?=\[\d+\]\s+doc_id=)", context_match.group(1))
    results = []
    for block in result_blocks:
        _header, separator, content = block.partition("\n")
        if separator and content.strip():
            results.append({"content": content.strip()})
    return evidence_answer(question_match.group(1).strip(), results)


def baseline() -> list[dict]:
    comparator = ChunkingStrategyComparator()
    rows: list[dict] = []
    for doc in load_documents(DATA_DIR)[:3]:
        for strategy, metrics in comparator.compare(doc.content, chunk_size=500).items():
            rows.append({
                "doc_id": doc.id,
                "strategy": strategy,
                "count": metrics["count"],
                "avg_length": round(metrics["avg_length"], 2),
            })
    return rows


def select_chunker(strategy: str, chunk_size: int):
    if strategy == "heading":
        return HeadingAwareChunker(chunk_size=chunk_size), f"HeadingAwareChunker(chunk_size={chunk_size})"
    if strategy == "recursive":
        return RecursiveChunker(chunk_size=chunk_size), f"RecursiveChunker(chunk_size={chunk_size})"
    if strategy == "fixed":
        overlap = max(0, min(100, chunk_size // 5))
        return FixedSizeChunker(chunk_size=chunk_size, overlap=overlap), (
            f"FixedSizeChunker(chunk_size={chunk_size}, overlap={overlap})"
        )
    max_sentences = max(1, chunk_size)
    return SentenceChunker(max_sentences_per_chunk=max_sentences), (
        f"SentenceChunker(max_sentences_per_chunk={max_sentences})"
    )


def run(provider: str, strategy: str = "heading", chunk_size: int = 1200) -> dict:
    embedder, backend = select_embedder(provider)
    chunker, chunker_name = select_chunker(strategy, chunk_size)
    store = build_knowledge_base(
        DATA_DIR,
        embedding_fn=embedder,
        chunker=chunker,
        collection_name="vinuni_library_f1",
    )
    agent = KnowledgeBaseAgent(store, llm_fn=extractive_llm)
    benchmark_rows = []
    for item in BENCHMARKS:
        results = store.search_with_filter(
            item["query"], top_k=3, metadata_filter=item["metadata_filter"]
        )
        combined = "\n".join(result["content"] for result in results)
        relevant_rank = next(
            (rank for rank, result in enumerate(results, start=1) if has_expected(result["content"], item["expected"])),
            None,
        )
        expected_in_top3 = has_expected(combined, item["expected"])
        answer = agent.answer(
            item["query"], top_k=3, metadata_filter=item["metadata_filter"]
        )
        answer_has_expected = has_expected(answer, item["expected"])
        points = 2 if relevant_rank == 1 and answer_has_expected else (1 if expected_in_top3 else 0)
        benchmark_rows.append({
            **item,
            "top_results": [
                {
                    "rank": rank,
                    "doc_id": result["metadata"].get("doc_id"),
                    "chunk_index": result["metadata"].get("chunk_index"),
                    "score": round(result["score"], 6),
                    "preview": " ".join(result["content"].split())[:360],
                }
                for rank, result in enumerate(results, start=1)
            ],
            "relevant_rank": relevant_rank,
            "expected_in_top3": expected_in_top3,
            "agent_answer": answer,
            "agent_answer_has_expected": answer_has_expected,
            "points": points,
        })

    return {
        "corpus": str(DATA_DIR),
        "document_count": len(load_documents(DATA_DIR)),
        "chunker": chunker_name,
        "embedding_backend": backend,
        "chunk_count": store.get_collection_size(),
        "baseline": baseline(),
        "benchmarks": benchmark_rows,
        "retrieval_points": sum(row["points"] for row in benchmark_rows),
        "top3_successes": sum(bool(row["expected_in_top3"]) for row in benchmark_rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["local", "lexical", "mock"], default="local")
    parser.add_argument(
        "--chunker",
        choices=["heading", "recursive", "fixed", "sentence"],
        default="heading",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1200,
        help="Character limit, except for sentence chunking where it is sentences per chunk.",
    )
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    result = run(args.provider, strategy=args.chunker, chunk_size=args.chunk_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "embedding_backend": result["embedding_backend"],
        "documents": result["document_count"],
        "chunks": result["chunk_count"],
        "top3_successes": result["top3_successes"],
        "retrieval_points": result["retrieval_points"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
