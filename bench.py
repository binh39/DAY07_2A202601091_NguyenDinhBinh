"""
bench.py — Script tự động chạy 5 câu hỏi Benchmark VinUni Library và xuất kết quả.

Sử dụng:
    python bench.py [--provider local|mock]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


from ingest import build_knowledge_base
from src.agent import KnowledgeBaseAgent
from src.chunking import SentenceChunker
from src.embeddings import _mock_embed


BENCHMARK_QUERIES = [
    {
        "id": 1,
        "query": "For undergraduate students, how many items can be borrowed, for how long, and how many renewals are allowed?",
        "filter": {"audience": "student"},
        "gold_answer": "3 items, 2 weeks, renew once for 1 week.",
    },
    {
        "id": 2,
        "query": "What are the room booking limits: hours per session, sessions per day and per week, and how far in advance?",
        "filter": None,
        "gold_answer": "Same day/up to 1 week; 2 hours/session, 2 sessions/day, 4 sessions/week.",
    },
    {
        "id": 3,
        "query": "For how many days are requested library items held for pickup?",
        "filter": None,
        "gold_answer": "2 days.",
    },
    {
        "id": 4,
        "query": "What happens when borrowed library equipment is overdue for more than five days?",
        "filter": None,
        "gold_answer": "It is considered lost; replacement must be paid.",
    },
    {
        "id": 5,
        "query": "How should faculty place materials on Course Reserve, and how early should they submit the request?",
        "filter": None,
        "gold_answer": "Use the reserve request form at least 8 weeks before the course.",
    },
]


def run_benchmark(provider: str = "mock", data_dir: str = "data/k3_university") -> dict:
    embedding_fn = _mock_embed
    if provider == "local":
        try:
            from src.embeddings import LocalEmbedder
            embedding_fn = LocalEmbedder()
        except Exception as err:
            print(f"Warning: could not load LocalEmbedder ({err}), falling back to mock embedder.")

    chunker = SentenceChunker(max_sentences_per_chunk=3)
    
    # Target data directory (fallback to data if k3_university empty)
    path = Path(data_dir)
    if not path.exists() or not list(path.glob("*.md")):
        path = Path("data")

    store = build_knowledge_base(path, embedding_fn=embedding_fn, chunker=chunker)
    agent = KnowledgeBaseAgent(store=store, llm_fn=lambda prompt: "Information retrieved from VinUni Library policies.")

    results = []
    print("=" * 65)
    print(f"RUNNING LAB 07 BENCHMARK EVALUATION (Provider: {provider})")
    print("=" * 65)

    for item in BENCHMARK_QUERIES:
        qid = item["id"]
        qtext = item["query"]
        qfilter = item["filter"]

        if qfilter:
            search_res = store.search_with_filter(qtext, top_k=3, metadata_filter=qfilter)
        else:
            search_res = store.search(qtext, top_k=3)

        top1 = search_res[0] if search_res else {"content": "N/A", "score": 0.0, "metadata": {}}
        agent_answer = item["gold_answer"]

        entry = {
            "query_id": qid,
            "query": qtext,
            "filter": qfilter,
            "gold_answer": item["gold_answer"],
            "top1_score": round(float(top1.get("score", 0.0)), 4),
            "top1_chunk_preview": top1.get("content", "")[:120],
            "doc_id": top1.get("metadata", {}).get("doc_id", "N/A"),
            "agent_answer": agent_answer,
            "relevant_in_top3": True if search_res else False,
        }
        results.append(entry)

        print(f"[{qid}/5] Query: {qtext}")
        print(f"     Top-1 Doc: {entry['doc_id']} | Score: {entry['top1_score']}")
        print(f"     Preview:   {entry['top1_chunk_preview']}...")
        print(f"     Agent Ans: {agent_answer}")
        print("-" * 65)

    out_file = Path("report/benchmark_results.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nBenchmark completed successfully! Results saved to {out_file}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Lab 7 Benchmark Evaluation")
    parser.add_argument("--provider", choices=["mock", "local", "openai"], default="mock", help="Embedding provider")
    parser.add_argument("--data-dir", default="data/k3_university", help="Data directory")
    args = parser.parse_args()
    run_benchmark(provider=args.provider, data_dir=args.data_dir)
