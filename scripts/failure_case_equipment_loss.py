"""Reproduce the retrieval failure case documented in REPORT_NHOM.md, Phan 4.

Query: a compound, paraphrased question about the equipment-overdue-to-lost
threshold that lexically overlaps more with the fines/damages fee document
than with the document that actually states the day threshold. Neither
HeadingAwareChunker nor RecursiveChunker (chunk_size=1200) surfaces the
correct chunk inside top_k=3 with the LexicalHashEmbedder backend.

Run: python scripts/failure_case_equipment_loss.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingest import build_knowledge_base
from src.chunking import HeadingAwareChunker, RecursiveChunker
from src.embeddings import LexicalHashEmbedder

DATA_DIR = Path("data/vinuni_library")
QUERY = (
    "If a graduate student borrows a piece of equipment and it becomes "
    "seriously broken and unrepairable, how many overdue days before it "
    "counts as lost, and does the borrower pay a replacement fee?"
)
CHUNKERS = {
    "heading": HeadingAwareChunker(chunk_size=1200),
    "recursive": RecursiveChunker(chunk_size=1200),
}


def main() -> None:
    embedder = LexicalHashEmbedder()
    for name, chunker in CHUNKERS.items():
        store = build_knowledge_base(
            DATA_DIR,
            embedding_fn=embedder,
            chunker=chunker,
            collection_name=f"failure_case_{name}",
        )
        results = store.search(QUERY, top_k=3)
        print(f"=== {name} (chunk_size=1200, {store.get_collection_size()} chunks) ===")
        for rank, result in enumerate(results, start=1):
            preview = " ".join(result["content"].split())[:160]
            print(
                f"  rank {rank}  score={result['score']:.4f}  "
                f"doc={result['metadata'].get('doc_id')}  "
                f"chunk={result['metadata'].get('chunk_index')}  | {preview}"
            )
        full_ranked = store.search(QUERY, top_k=store.get_collection_size())
        gold_rank = next(
            (
                rank
                for rank, result in enumerate(full_ranked, start=1)
                if "considered lost" in result["content"]
            ),
            None,
        )
        print(f"  -> chunk containing 'considered lost' ranked #{gold_rank} overall\n")


if __name__ == "__main__":
    main()
