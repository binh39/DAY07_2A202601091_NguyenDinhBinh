from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.

    Retrieval-augmented generation (RAG) pattern:
        1. Retrieve top-k relevant chunks from the store.
        2. Build a prompt with the chunks as context.
        3. Call the LLM to generate an answer.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3) -> str:
        results = self.store.search(question, top_k=top_k)
        context = "\n\n".join(
            f"[Nguồn {index}]\n{result['content']}"
            for index, result in enumerate(results, start=1)
        )
        prompt = (
            "Hãy trả lời câu hỏi chỉ dựa trên ngữ cảnh được cung cấp. "
            "Nếu ngữ cảnh không chứa câu trả lời, hãy nói rằng không đủ thông tin.\n\n"
            f"Ngữ cảnh:\n{context or '[Không tìm thấy ngữ cảnh phù hợp]'}\n\n"
            f"Câu hỏi: {question}\n"
            "Trả lời:"
        )
        return self.llm_fn(prompt)
