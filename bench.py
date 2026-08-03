from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

from ingest import build_knowledge_base
from src import (
    KnowledgeBaseAgent,
    RecursiveChunker,
    _mock_embed,
    compute_similarity,
)


DATA_DIR = Path("data/library-services")
OUTPUT_PATH = Path("benchmark_results.md")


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
                section = "\n".join(current).strip()
                if section:
                    sections.append(section)
                current = [line]
            else:
                current.append(line)
        final_section = "\n".join(current).strip()
        if final_section:
            sections.append(final_section)

        chunks: list[str] = []
        for section in sections:
            chunks.extend(self._fallback.chunk(section))
        return chunks


BENCHMARKS = [
    {
        "query": "Sinh viên được mượn tài liệu tham khảo mã M.xxx tối đa bao nhiêu cuốn và trong bao lâu?",
        "gold": "Tối đa 3 tài liệu mỗi lượt trong thời hạn tối đa 15 ngày.",
        "doc_id": "hnmu-library-rules",
        "metadata_filter": {"audience": "student"},
    },
    {
        "query": "Theo chính sách HNMU, sinh viên được mượn tối đa bao nhiêu giáo trình mã GT.xxx hoặc M2VL.xxx mỗi lượt?",
        "gold": "Sinh viên được mượn về tối đa 5 giáo trình mỗi lượt.",
        "doc_id": "hnmu-library-rules",
        "metadata_filter": None,
    },
    {
        "query": "Mỗi lần bạn đọc được mượn tối đa bao nhiêu cuốn tại Thư viện Đại học Khoa học Tự nhiên?",
        "gold": "Mỗi lần được mượn tối đa 5 cuốn.",
        "doc_id": "hcmus-circulation-service",
        "metadata_filter": None,
    },
    {
        "query": "Tài liệu của HCMUS được gia hạn khi nào và tài liệu quá hạn có được gia hạn không?",
        "gold": "Có thể gia hạn trong vòng 2 ngày trước hạn; tài liệu quá hạn không được gia hạn.",
        "doc_id": "hcmus-circulation-service",
        "metadata_filter": None,
    },
    {
        "query": "Sinh viên làm thủ tục mượn sách ở đâu tại cơ sở Thủ Đức của HCMUS?",
        "gold": "Làm thủ tục tại phòng C111 ở cơ sở Thủ Đức.",
        "doc_id": "hcmus-circulation-service",
        "metadata_filter": None,
    },
]


SIMILARITY_PAIRS = [
    (
        "Sinh viên được mượn tối đa ba tài liệu trong 15 ngày.",
        "Thời hạn mượn của sinh viên là 15 ngày với tối đa 3 cuốn.",
        "cao",
    ),
    (
        "Tài liệu có thể được gia hạn trước ngày hết hạn.",
        "Bạn đọc được kéo dài thời gian mượn trước khi sách đến hạn.",
        "cao",
    ),
    (
        "Thư viện cung cấp dịch vụ mượn trả sách cho sinh viên.",
        "Công thức nấu phở cần chuẩn bị nước dùng và gia vị.",
        "thấp",
    ),
    (
        "Tại cơ sở Thủ Đức, sinh viên mượn sách ở phòng C111.",
        "Phòng C111 là nơi làm thủ tục mượn tài liệu tại cơ sở Thủ Đức.",
        "cao",
    ),
    (
        "Luận văn và báo cáo khoa học được sử dụng tại thư viện.",
        "Dự báo thời tiết ngày mai có mưa lớn trên diện rộng.",
        "thấp",
    ),
]


def _extractive_llm(prompt: str) -> str:
    """Return a short extract from retrieved context; no external LLM is required."""
    context = prompt.split("Ngữ cảnh:\n", 1)[-1].split("\n\nCâu hỏi:", 1)[0]
    top_context = context.split("[Nguồn 2]", 1)[0].replace("[Nguồn 1]", "").strip()
    compact = " ".join(top_context.split())
    return f"Trích đoạn căn cứ: {compact[:280]}"


def _select_embedder(provider: str):
    if provider == "mock":
        return _mock_embed
    return OfflineLocalEmbedder()


def run_benchmark(provider: str, data_dir: Path, output_path: Path) -> int:
    embedder = _select_embedder(provider)
    backend = getattr(embedder, "_backend_name", embedder.__class__.__name__)
    store = build_knowledge_base(
        data_dir,
        embedding_fn=embedder,
        chunker=HeadingSectionChunker(),
        collection_name="library_personal_benchmark",
    )
    agent = KnowledgeBaseAgent(store=store, llm_fn=_extractive_llm)

    lines = [
        "# Kết quả benchmark cá nhân",
        "",
        f"- Backend: `{backend}`",
        f"- Dữ liệu: `{data_dir.as_posix()}`",
        "- Chunker: `HeadingSectionChunker(chunk_size=650)`",
        f"- Tổng số chunk: **{store.get_collection_size()}**",
        "",
        "## Kết quả 5 câu hỏi",
        "",
        "| # | Query | Gold answer | Top-1 doc | Top-1 score | Vị trí doc đúng | Điểm retrieval |",
        "|---|---|---|---|---:|---:|---:|",
    ]

    total_points = 0
    detailed_results: list[tuple[int, dict, list[dict], str]] = []
    for index, item in enumerate(BENCHMARKS, start=1):
        metadata_filter = item["metadata_filter"]
        if metadata_filter:
            results = store.search_with_filter(
                item["query"], top_k=3, metadata_filter=metadata_filter
            )
        else:
            results = store.search(item["query"], top_k=3)

        relevant_position = next(
            (
                position
                for position, result in enumerate(results, start=1)
                if result["metadata"].get("doc_id") == item["doc_id"]
            ),
            None,
        )
        points = 2 if relevant_position == 1 else 1 if relevant_position else 0
        total_points += points
        top = results[0] if results else {"metadata": {}, "score": 0.0}
        agent_answer = agent.answer(item["query"], top_k=3)
        detailed_results.append((index, item, results, agent_answer))
        lines.append(
            f"| {index} | {item['query']} | {item['gold']} | "
            f"{top['metadata'].get('doc_id', 'N/A')} | {top['score']:.4f} | "
            f"{relevant_position or '—'} | {points}/2 |"
        )

    lines.extend(
        [
            "",
            f"**Điểm bằng chứng retrieval: {total_points}/10.**",
            "",
            "> Điểm này đo vị trí tài liệu chứa gold answer: top-1 = 2, "
            "top-2/3 = 1, không có trong top-3 = 0.",
            "",
            "## Chi tiết top-3 và câu trả lời trích xuất",
            "",
        ]
    )
    for index, item, results, agent_answer in detailed_results:
        lines.extend([f"### Câu {index}", "", f"- Metadata filter: `{item['metadata_filter']}`"])
        for position, result in enumerate(results, start=1):
            preview = " ".join(result["content"].split())[:180]
            lines.append(
                f"- Top-{position}: `{result['metadata'].get('doc_id')}`, "
                f"score `{result['score']:.4f}` — {preview}"
            )
        lines.extend([f"- Agent: {agent_answer}", ""])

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
    print(f"Chunks: {store.get_collection_size()}")
    print(f"Retrieval evidence score: {total_points}/10")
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
    args = parser.parse_args()
    return run_benchmark(args.provider, args.data_dir, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
