from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from ingest import build_knowledge_base
from src import (
    FixedSizeChunker,
    RecursiveChunker,
    SentenceChunker,
    _mock_embed,
    compute_similarity,
)


DATA_DIR = Path("data/vinuni_library")
OUTPUT_PATH = Path("benchmark_results.md")
GROUP_OUTPUT_PATH = Path("report/benchmark_results.json")


class OfflineLocalEmbedder:
    """Offline UTF-8 character n-gram embedder for Vietnamese retrieval."""

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import HashingVectorizer

        self._vectorizer = HashingVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 5),
            n_features=8192,
            alternate_sign=False,
            norm="l2",
        )
        self._backend_name = "offline local UTF-8 char n-gram hashing"

    def __call__(self, text: str) -> list[float]:
        embedding = self._vectorizer.transform([text]).toarray()[0]
        return [float(value) for value in embedding.tolist()]


class HeadingSectionChunker:
    """Keep Markdown headings with their section, then split oversized sections."""

    def __init__(self, chunk_size: int = 650) -> None:
        self.chunk_size = chunk_size
        self._fallback = RecursiveChunker(chunk_size=chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        sections: list[str] = []
        current: list[str] = []
        for line in text.splitlines():
            if re.match(r"^#{1,6}\s+", line) and current:
                has_body = any(
                    part.strip() and not re.match(r"^#{1,6}\s+", part)
                    for part in current
                )
                if has_body:
                    section = "\n".join(current).strip()
                    if section:
                        sections.append(section)
                    current = [line]
                else:
                    current.append(line)
            else:
                current.append(line)
        final_section = "\n".join(current).strip()
        if final_section:
            sections.append(final_section)

        chunks: list[str] = []
        for section in sections:
            if len(section) <= self.chunk_size:
                chunks.append(section)
                continue

            lines = section.splitlines()
            heading_lines: list[str] = []
            body_start = 0
            for index, line in enumerate(lines):
                if re.match(r"^#{1,6}\s+", line):
                    heading_lines.append(line.strip())
                    body_start = index + 1
                elif not line.strip() and heading_lines:
                    body_start = index + 1
                else:
                    break
            heading = "\n".join(heading_lines)
            body = "\n".join(lines[body_start:]).strip()
            if not heading or not body:
                chunks.extend(self._fallback.chunk(section))
                continue

            body_limit = max(1, self.chunk_size - len(heading) - 2)
            body_chunks = RecursiveChunker(chunk_size=body_limit).chunk(body)
            chunks.extend(f"{heading}\n\n{piece}" for piece in body_chunks)
        return chunks


class ParagraphChunker:
    """Join complete paragraphs up to a size limit for the group comparison."""

    def __init__(self, chunk_size: int = 800) -> None:
        self.chunk_size = chunk_size
        self._fallback = RecursiveChunker(chunk_size=chunk_size)

    def chunk(self, text: str) -> list[str]:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        chunks: list[str] = []
        current = ""
        for paragraph in paragraphs:
            if len(paragraph) > self.chunk_size:
                if current:
                    chunks.append(current)
                    current = ""
                chunks.extend(self._fallback.chunk(paragraph))
            elif not current:
                current = paragraph
            elif len(current) + 2 + len(paragraph) <= self.chunk_size:
                current = f"{current}\n\n{paragraph}"
            else:
                chunks.append(current)
                current = paragraph
        if current:
            chunks.append(current)
        return chunks


BENCHMARKS = [
    {
        "type": "số liệu + metadata filter",
        "query": "How many items may a library patron borrow and for how long?",
        "gold": "For the student audience: up to 3 items for two weeks per item.",
        "doc_id": "undergraduate-library-services",
        "expected_section": "Borrowing privileges",
        "evidence_phrases": ["borrow up to 3 items during two weeks per item"],
        "metadata_filter": {"audience": "student"},
    },
    {
        "type": "điều kiện",
        "query": "When is renewal of a library item not allowed?",
        "gold": "An overdue item cannot be renewed, and renewal is not allowed if someone else has requested the item.",
        "doc_id": "library-access-services-policy",
        "expected_section": "Borrowing Rules / Renewals",
        "evidence_phrases": [
            "overdue items can't be renewed",
            "only if no one else has requested the item",
        ],
        "metadata_filter": None,
    },
    {
        "type": "quy trình",
        "query": "How should faculty place materials on Course Reserve, and when must they submit the request?",
        "gold": "Submit the reserve request form from the website or first-floor circulation desk at least 8 weeks before the course starts.",
        "doc_id": "library-course-reserve",
        "expected_section": "For Faculty",
        "evidence_phrases": ["reserve request form", "at least 8 weeks"],
        "metadata_filter": None,
    },
    {
        "type": "liệt kê",
        "query": "Who may access the VinUni 24/7 Learning Space after the library closes?",
        "gold": "Current VinUni students, faculty, and staff.",
        "doc_id": "library-hours-access",
        "expected_section": "Access",
        "evidence_phrases": [
            "restricted to current vinuni students, faculty, and staff"
        ],
        "metadata_filter": None,
    },
    {
        "type": "ngoại lệ",
        "query": "Under which exceptional circumstances may a VinUni library overdue fine be waived?",
        "gold": "Only for unforeseen circumstances, such as hospitalization or serious illness, that made timely return or renewal impossible.",
        "doc_id": "library-fines-damages",
        "expected_section": "Library Fines Damage and Replacement Charges",
        "evidence_phrases": ["unforeseen circumstances", "hospitalization or serious illness"],
        "metadata_filter": None,
    },
]


SIMILARITY_PAIRS = [
    (
        "Undergraduate students may borrow three items for two weeks.",
        "The undergraduate loan limit is 3 items with a two-week period.",
        "cao",
    ),
    (
        "Study rooms can be booked for no more than two hours per session.",
        "Each room reservation has a maximum duration of 2 hours.",
        "cao",
    ),
    (
        "VinUni Library provides borrowing services for students.",
        "A traditional soup recipe requires vegetables and spices.",
        "thấp",
    ),
    (
        "Students may use at most two course reserve items for two hours.",
        "The course reserve limit is 2 items with a maximum use time of 2 hours.",
        "cao",
    ),
    (
        "Late library materials may result in an overdue fine.",
        "Tomorrow's weather forecast predicts heavy rain.",
        "thấp",
    ),
]


# Đây là bộ query đã khóa của nhóm. Benchmark cá nhân và benchmark so sánh
# đều dùng chính object này để tránh vô tình thay đổi query giữa các strategy.
GROUP_BENCHMARKS = BENCHMARKS


GROUP_STRATEGIES = [
    ("Pham Dinh Minh", "HeadingSection(1200)", lambda: HeadingSectionChunker(1200)),
    ("Pham Duc Trung", "Recursive(500)", lambda: RecursiveChunker(chunk_size=500)),
    ("Dong Dai Huy", "Sentence(3)", lambda: SentenceChunker(max_sentences_per_chunk=3)),
    ("Nguyen Dinh Binh", "Fixed(500,50)", lambda: FixedSizeChunker(chunk_size=500, overlap=50)),
    ("Nguyen Quang Tuong", "Paragraph(800)", lambda: ParagraphChunker(800)),
]


def _extractive_llm(prompt: str) -> str:
    """Return a short extract from retrieved context; no external LLM is required."""
    context = prompt.split("Ngữ cảnh:\n", 1)[-1].split("\n\nCâu hỏi:", 1)[0]
    top_context = re.split(r"\[Nguồn 2(?::[^]]+)?\]", context, maxsplit=1)[0]
    top_context = re.sub(r"^\[Nguồn 1(?::[^]]+)?\]\s*", "", top_context).strip()
    compact = " ".join(top_context.split())
    return f"Trích đoạn căn cứ: {compact[:600]}"


def _answer_from_retrieval(question: str, results: list[dict]) -> str:
    """Ground the benchmark answer in the exact filtered/unfiltered result set."""
    if not results:
        return "Không đủ thông tin: không có context truy xuất."
    context = "\n\n".join(
        (
            f"[Nguồn {index}: "
            f"{result['metadata'].get('doc_id') or result['id']}]\n"
            f"{result['content']}"
        )
        for index, result in enumerate(results, start=1)
    )
    prompt = (
        "Hãy trả lời câu hỏi chỉ dựa trên ngữ cảnh được cung cấp. "
        "Nếu ngữ cảnh không chứa câu trả lời, hãy nói rằng không đủ thông tin.\n\n"
        f"Ngữ cảnh:\n{context}\n\n"
        f"Câu hỏi: {question}\n"
        "Trả lời:"
    )
    return _extractive_llm(prompt)


def _select_embedder(provider: str):
    if provider == "mock":
        return _mock_embed
    return OfflineLocalEmbedder()


def _normalize_evidence(text: str) -> str:
    """Normalize punctuation and whitespace before exact evidence checks."""
    return " ".join(text.lower().replace("’", "'").replace("‘", "'").split())


def _contains_evidence(content: str, evidence_phrases: list[str]) -> bool:
    normalized = _normalize_evidence(content)
    return all(_normalize_evidence(phrase) in normalized for phrase in evidence_phrases)


def _relevance_reason(content: str, evidence_phrases: list[str]) -> str:
    normalized = _normalize_evidence(content)
    missing = [
        phrase
        for phrase in evidence_phrases
        if _normalize_evidence(phrase) not in normalized
    ]
    if not missing:
        return "contains all required evidence phrases"
    return "missing evidence: " + "; ".join(missing)


def _evaluate_results(item: dict, results: list[dict]) -> tuple[int | None, bool, int]:
    """Score answer-bearing chunks, not merely a matching document ID."""
    relevant_position = next(
        (
            position
            for position, result in enumerate(results, start=1)
            if _contains_evidence(result["content"], item["evidence_phrases"])
        ),
        None,
    )
    # The deterministic extractive agent answers from top-1, so its answer is
    # correct exactly when top-1 contains every required evidence phrase.
    answer_correct = bool(
        results and _contains_evidence(results[0]["content"], item["evidence_phrases"])
    )
    points = 2 if relevant_position == 1 and answer_correct else 1 if relevant_position else 0
    return relevant_position, answer_correct, points


def _search_item(store, item: dict, apply_filter: bool = True) -> list[dict]:
    if apply_filter and item["metadata_filter"]:
        return store.search_with_filter(
            item["query"], top_k=3, metadata_filter=item["metadata_filter"]
        )
    return store.search(item["query"], top_k=3)


def run_benchmark(provider: str, data_dir: Path, output_path: Path) -> int:
    embedder = _select_embedder(provider)
    backend = getattr(embedder, "_backend_name", embedder.__class__.__name__)
    store = build_knowledge_base(
        data_dir,
        embedding_fn=embedder,
        chunker=RecursiveChunker(chunk_size=500),
        collection_name="library_personal_benchmark",
    )
    lines = [
        "# Kết quả benchmark cá nhân",
        "",
        f"- Backend: `{backend}`",
        f"- Dữ liệu: `{data_dir.as_posix()}`",
        "- Strategy: `RecursiveChunker(chunk_size=500)` (Phạm Đức Trung)",
        f"- Tổng số chunk: **{store.get_collection_size()}**",
        "",
        "## Kết quả 5 câu hỏi",
        "",
        "| # | Loại | Query | Gold answer | Doc/section kỳ vọng | Top-1 doc | Top-1 score | Vị trí evidence | Agent đúng | Điểm |",
        "|---|---|---|---|---|---|---:|---:|---|---:|",
    ]

    total_points = 0
    detailed_results: list[tuple[int, dict, list[dict], str]] = []
    for index, item in enumerate(BENCHMARKS, start=1):
        metadata_filter = item["metadata_filter"]
        results = _search_item(store, item)
        relevant_position, answer_correct, points = _evaluate_results(item, results)
        total_points += points
        top = results[0] if results else {"metadata": {}, "score": 0.0}
        agent_answer = _answer_from_retrieval(item["query"], results)
        detailed_results.append((index, item, results, agent_answer, answer_correct))
        lines.append(
            f"| {index} | {item['type']} | {item['query']} | {item['gold']} | "
            f"{item['doc_id']} / {item['expected_section']} | "
            f"{top['metadata'].get('doc_id', 'N/A')} | {top['score']:.4f} | "
            f"{relevant_position or '—'} | {'Có' if answer_correct else 'Không'} | {points}/2 |"
        )

    lines.extend(
        [
            "",
            f"**Điểm bằng chứng retrieval: {total_points}/10.**",
            "",
            "> Chấm ở mức chunk: 2 điểm khi top-1 chứa đủ evidence và agent trả lời "
            "đúng; 1 điểm khi evidence chỉ ở top-2/3; 0 điểm khi top-3 thiếu evidence.",
            "",
            "## Chi tiết top-3 và câu trả lời trích xuất",
            "",
        ]
    )
    for index, item, results, agent_answer, answer_correct in detailed_results:
        lines.extend([f"### Câu {index}", "", f"- Metadata filter: `{item['metadata_filter']}`"])
        for position, result in enumerate(results, start=1):
            preview = " ".join(result["content"].split())[:180].rstrip()
            relevant = _contains_evidence(result["content"], item["evidence_phrases"])
            lines.append(
                f"- Top-{position}: `{result['metadata'].get('doc_id')}`, "
                f"chunk `{result['metadata'].get('chunk_index')}`, score "
                f"`{result['score']:.4f}`, relevant `{'Có' if relevant else 'Không'}` "
                f"({_relevance_reason(result['content'], item['evidence_phrases'])}) — {preview}"
            )
        lines.extend(
            [
                f"- Agent: {agent_answer}",
                f"- Agent đúng theo evidence: `{'Có' if answer_correct else 'Không'}`",
            ]
        )
        if metadata_filter:
            unfiltered = _search_item(store, item, apply_filter=False)
            filtered_signature = [
                (r["metadata"].get("doc_id"), r["metadata"].get("chunk_index"))
                for r in results
            ]
            unfiltered_signature = [
                (r["metadata"].get("doc_id"), r["metadata"].get("chunk_index"))
                for r in unfiltered
            ]
            unfiltered_position, _, _ = _evaluate_results(item, unfiltered)
            lines.extend(
                [
                    f"- A/B filter — filtered top-3: `{filtered_signature}`",
                    f"- A/B filter — unfiltered top-3: `{unfiltered_signature}`",
                    f"- A/B thay đổi kết quả: `{filtered_signature != unfiltered_signature}`; "
                    f"evidence không filter ở vị trí `{unfiltered_position or '—'}`",
                ]
            )
        lines.append("")
        print(f"Query {index} ({item['type']}): {item['query']}")
        for position, result in enumerate(results, start=1):
            preview = " ".join(result["content"].split())[:120].rstrip()
            relevant = _contains_evidence(result["content"], item["evidence_phrases"])
            print(
                f"  Top-{position}: score={result['score']:.4f} "
                f"doc_id={result['metadata'].get('doc_id')} "
                f"chunk={result['metadata'].get('chunk_index')} "
                f"relevant={'yes' if relevant else 'no'} preview={preview}"
            )

    lines.extend(
        [
            "## Dự đoán và điểm cosine của 5 cặp câu",
            "",
            "| # | Câu A | Câu B | Dự đoán | Điểm thực tế |",
            "|---|---|---|---|---:|",
        ]
    )
    for index, (sentence_a, sentence_b, prediction) in enumerate(SIMILARITY_PAIRS, start=1):
        score = compute_similarity(embedder(sentence_a), embedder(sentence_b))
        lines.append(
            f"| {index} | {sentence_a} | {sentence_b} | {prediction} | {score:.4f} |"
        )

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Backend: {backend}")
    print("Strategy: RecursiveChunker(chunk_size=500)")
    print(f"Chunks: {store.get_collection_size()}")
    print(f"Retrieval evidence score: {total_points}/10")
    print(f"Saved: {output_path}")
    return 0


def run_group_benchmark(provider: str, data_dir: Path, output_path: Path) -> int:
    """Compare the five assigned chunking strategies on one fixed query set."""
    embedder = _select_embedder(provider)
    backend = getattr(embedder, "_backend_name", embedder.__class__.__name__)
    payload = {
        "backend": backend,
        "data_dir": data_dir.as_posix(),
        "scoring": "answer-bearing chunk at top-1 and correct extractive answer = 2; evidence at top-2/3 = 1; no evidence in top-3 = 0",
        "queries": GROUP_BENCHMARKS,
        "strategies": [],
    }

    for owner, strategy_name, factory in GROUP_STRATEGIES:
        store = build_knowledge_base(
            data_dir,
            embedding_fn=embedder,
            chunker=factory(),
            collection_name=f"group_{re.sub(r'[^a-z0-9]+', '_', strategy_name.lower())}",
        )
        strategy_result = {
            "owner": owner,
            "strategy": strategy_name,
            "chunk_count": store.get_collection_size(),
            "retrieval_score": 0,
            "results": [],
            "filter_ab": [],
        }
        for index, item in enumerate(GROUP_BENCHMARKS, start=1):
            results = _search_item(store, item)
            relevant_position, answer_correct, points = _evaluate_results(item, results)
            agent_answer = _answer_from_retrieval(item["query"], results)
            strategy_result["retrieval_score"] += points
            strategy_result["results"].append(
                {
                    "query_id": index,
                    "relevant_position": relevant_position,
                    "answer_correct": answer_correct,
                    "agent_answer": agent_answer,
                    "points": points,
                    "top_3": [
                        {
                            "rank": rank,
                            "doc_id": result["metadata"].get("doc_id"),
                            "chunk_index": result["metadata"].get("chunk_index"),
                            "score": round(float(result["score"]), 6),
                            "relevant": _contains_evidence(
                                result["content"], item["evidence_phrases"]
                            ),
                            "relevance_reason": _relevance_reason(
                                result["content"], item["evidence_phrases"]
                            ),
                            "preview": " ".join(result["content"].split())[:240].rstrip(),
                        }
                        for rank, result in enumerate(results, start=1)
                    ],
                }
            )
            if item["metadata_filter"]:
                unfiltered = _search_item(store, item, apply_filter=False)
                filtered_signature = [
                    [r["metadata"].get("doc_id"), r["metadata"].get("chunk_index")]
                    for r in results
                ]
                unfiltered_signature = [
                    [r["metadata"].get("doc_id"), r["metadata"].get("chunk_index")]
                    for r in unfiltered
                ]
                unfiltered_position, unfiltered_answer_correct, _ = _evaluate_results(
                    item, unfiltered
                )
                strategy_result["filter_ab"].append(
                    {
                        "query_id": index,
                        "filtered_top_3": filtered_signature,
                        "unfiltered_top_3": unfiltered_signature,
                        "changed": filtered_signature != unfiltered_signature,
                        "filtered_evidence_position": relevant_position,
                        "unfiltered_evidence_position": unfiltered_position,
                        "filtered_answer_correct": answer_correct,
                        "unfiltered_answer_correct": unfiltered_answer_correct,
                        "unfiltered_agent_answer": _answer_from_retrieval(
                            item["query"], unfiltered
                        ),
                        "unfiltered_details": [
                            {
                                "rank": rank,
                                "doc_id": result["metadata"].get("doc_id"),
                                "chunk_index": result["metadata"].get("chunk_index"),
                                "score": round(float(result["score"]), 6),
                                "relevant": _contains_evidence(
                                    result["content"], item["evidence_phrases"]
                                ),
                                "relevance_reason": _relevance_reason(
                                    result["content"], item["evidence_phrases"]
                                ),
                            }
                            for rank, result in enumerate(unfiltered, start=1)
                        ],
                    }
                )
        payload["strategies"].append(strategy_result)
        print(
            f"{strategy_name}: {strategy_result['chunk_count']} chunks, "
            f"{strategy_result['retrieval_score']}/10"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Saved: {output_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the personal library retrieval benchmark.")
    parser.add_argument(
        "--provider",
        choices=("local", "mock"),
        default=os.getenv("EMBEDDING_PROVIDER", "local"),
    )
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    parser.add_argument(
        "--suite", choices=("personal", "group", "all"), default="personal"
    )
    parser.add_argument("--group-output", type=Path, default=GROUP_OUTPUT_PATH)
    args = parser.parse_args()
    if args.suite in {"personal", "all"}:
        run_benchmark(args.provider, args.data_dir, args.output)
    if args.suite in {"group", "all"}:
        run_group_benchmark(args.provider, args.data_dir, args.group_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
