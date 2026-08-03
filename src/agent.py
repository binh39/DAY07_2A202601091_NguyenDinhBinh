from __future__ import annotations

from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """A small retrieval-augmented agent grounded in an ``EmbeddingStore``."""

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(
        self,
        question: str,
        top_k: int = 3,
        metadata_filter: dict | None = None,
    ) -> str:
        """Retrieve evidence, build a traceable prompt, then call the LLM.

        ``metadata_filter`` is optional so existing callers retain the original
        API while audience-specific benchmark questions can use pre-filtering.
        """
        results = self.store.search_with_filter(
            question,
            top_k=top_k,
            metadata_filter=metadata_filter,
        )
        if not results:
            return "Không tìm thấy ngữ cảnh phù hợp trong cơ sở tri thức."

        context_parts = []
        for index, result in enumerate(results, start=1):
            metadata = result.get("metadata", {})
            doc_id = metadata.get("doc_id", result.get("id", "unknown"))
            source = metadata.get("source_url") or metadata.get("source") or "không rõ nguồn"
            context_parts.append(
                f"[{index}] doc_id={doc_id}; source={source}\n{result['content']}"
            )

        context = "\n\n".join(context_parts)
        prompt = (
            "Chỉ trả lời câu hỏi bằng thông tin trong phần Context. "
            "Nếu Context không đủ, hãy nói rõ rằng chưa đủ thông tin. "
            "Khi có thể, hãy dẫn số thứ tự nguồn như [1] hoặc [2].\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n"
            "Answer:"
        )
        return self.llm_fn(prompt)
