from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.

    Rules:
        - Each chunk is at most chunk_size characters long.
        - Consecutive chunks share overlap characters.
        - The last chunk contains whatever remains.
        - If text is shorter than chunk_size, return [text].
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        step = self.chunk_size - self.overlap
        chunks: list[str] = []
        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            chunks.append(chunk)
            if start + self.chunk_size >= len(text):
                break
        return chunks


class SentenceChunker:
    """
    Split text into chunks of at most max_sentences_per_chunk sentences.

    Sentence detection: split on ". ", "! ", "? " or ".\n".
    Strip extra whitespace from each chunk.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []

        sentences = [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])(?:[ \t]+|\n+)", text)
            if sentence.strip()
        ]
        return [
            " ".join(sentences[index : index + self.max_sentences_per_chunk])
            for index in range(0, len(sentences), self.max_sentences_per_chunk)
        ]


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\n\n", "\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = max(1, chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        return [piece.strip() for piece in self._split(text, self.separators) if piece.strip()]

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        if not current_text:
            return []
        if len(current_text) <= self.chunk_size:
            return [current_text]
        if not remaining_separators or remaining_separators[0] == "":
            return [
                current_text[start : start + self.chunk_size]
                for start in range(0, len(current_text), self.chunk_size)
            ]

        separator = remaining_separators[0]
        lower_priority = remaining_separators[1:]
        if separator not in current_text:
            return self._split(current_text, lower_priority)

        raw_parts = current_text.split(separator)
        parts = [
            part + (separator if index < len(raw_parts) - 1 else "")
            for index, part in enumerate(raw_parts)
            if part or index < len(raw_parts) - 1
        ]

        chunks: list[str] = []
        buffer = ""
        for part in parts:
            if len(part) > self.chunk_size:
                if buffer:
                    chunks.append(buffer)
                    buffer = ""
                chunks.extend(self._split(part, lower_priority))
            elif len(buffer) + len(part) <= self.chunk_size:
                buffer += part
            else:
                if buffer:
                    chunks.append(buffer)
                buffer = part

        if buffer:
            chunks.append(buffer)
        return chunks


class HeadingAwareChunker:
    """Chunk Markdown by heading while retaining each heading as context.

    Sections longer than ``chunk_size`` are recursively split.  The heading is
    prepended to every resulting part, which makes policy fragments meaningful
    even when retrieval returns them without the rest of the document.
    """

    def __init__(self, chunk_size: int = 700) -> None:
        self.chunk_size = max(80, chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text.strip():
            return []

        sections: list[tuple[str, str]] = []
        heading = ""
        body: list[str] = []
        for line in text.splitlines():
            if re.match(r"^#{1,6}\s+\S", line):
                if heading or any(piece.strip() for piece in body):
                    sections.append((heading, "\n".join(body).strip()))
                heading, body = line.strip(), []
            else:
                body.append(line)
        if heading or any(piece.strip() for piece in body):
            sections.append((heading, "\n".join(body).strip()))

        chunks: list[str] = []
        for section_heading, section_body in sections:
            prefix = f"{section_heading}\n\n" if section_heading else ""
            available = max(40, self.chunk_size - len(prefix))
            pieces = RecursiveChunker(chunk_size=available).chunk(section_body)
            if pieces:
                chunks.extend((prefix + piece).strip() for piece in pieces)
        return [chunk for chunk in chunks if chunk]


class ParagraphChunker:
    """Group complete Markdown paragraphs up to a target character size."""

    def __init__(self, chunk_size: int = 800) -> None:
        self.chunk_size = max(80, chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text.strip():
            return []

        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        chunks: list[str] = []
        buffer = ""
        for paragraph in paragraphs:
            if len(paragraph) > self.chunk_size:
                if buffer:
                    chunks.append(buffer)
                    buffer = ""
                chunks.extend(RecursiveChunker(chunk_size=self.chunk_size).chunk(paragraph))
                continue

            candidate = f"{buffer}\n\n{paragraph}" if buffer else paragraph
            if len(candidate) <= self.chunk_size:
                buffer = candidate
            else:
                chunks.append(buffer)
                buffer = paragraph
        if buffer:
            chunks.append(buffer)
        return chunks


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    magnitude_a = math.sqrt(_dot(vec_a, vec_a))
    magnitude_b = math.sqrt(_dot(vec_b, vec_b))
    if magnitude_a == 0.0 or magnitude_b == 0.0:
        return 0.0
    return _dot(vec_a, vec_b) / (magnitude_a * magnitude_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        strategies = {
            "fixed_size": FixedSizeChunker(chunk_size=chunk_size, overlap=0),
            "by_sentences": SentenceChunker(),
            "recursive": RecursiveChunker(chunk_size=chunk_size),
        }
        comparison: dict = {}
        for name, chunker in strategies.items():
            chunks = chunker.chunk(text)
            count = len(chunks)
            comparison[name] = {
                "count": count,
                "avg_length": sum(len(chunk) for chunk in chunks) / count if count else 0.0,
                "chunks": chunks,
            }
        return comparison
