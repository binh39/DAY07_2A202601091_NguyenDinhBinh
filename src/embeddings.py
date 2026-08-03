from __future__ import annotations

import hashlib
import math
import re

# Multilingual model suitable for the Vietnamese corpora used in this Lab.
# The local backend remains optional; required checkpoints use MockEmbedder.
LOCAL_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_PROVIDER_ENV = "EMBEDDING_PROVIDER"


class MockEmbedder:
    """Deterministic embedding backend used by tests and default classroom runs."""

    def __init__(self, dim: int = 64) -> None:
        self.dim = dim
        self._backend_name = "mock embeddings fallback"

    def __call__(self, text: str) -> list[float]:
        digest = hashlib.md5(text.encode()).hexdigest()
        seed = int(digest, 16)
        vector = []
        for _ in range(self.dim):
            seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
            vector.append((seed / 0xFFFFFFFF) * 2 - 1)
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class LocalEmbedder:
    """Sentence Transformers-backed local embedder."""

    def __init__(self, model_name: str = LOCAL_EMBEDDING_MODEL) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self._backend_name = model_name
        self.model = SentenceTransformer(model_name)

    def __call__(self, text: str) -> list[float]:
        embedding = self.model.encode(text, normalize_embeddings=True)
        if hasattr(embedding, "tolist"):
            return embedding.tolist()
        return [float(value) for value in embedding]


class LexicalHashEmbedder:
    """Dependency-free local lexical embedding for offline fallback runs.

    It hashes English word unigrams and adjacent bigrams into a fixed vector and
    L2-normalizes it. Unlike ``MockEmbedder``, similar vocabulary produces a
    meaningful similarity score, though it cannot model synonyms as well as a
    trained multilingual model.
    """

    STOPWORDS = {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "how", "in", "is", "it", "of", "on", "or", "the", "to", "what",
        "when", "with",
    }

    def __init__(self, dim: int = 2048) -> None:
        self.dim = dim
        self._backend_name = f"lexical hashing ({dim} dimensions)"

    def __call__(self, text: str) -> list[float]:
        tokens = [
            token for token in re.findall(r"[a-z0-9]+", text.lower())
            if token not in self.STOPWORDS
        ]
        features = [(token, 1.0) for token in tokens]
        features.extend((f"{left}_{right}", 1.5) for left, right in zip(tokens, tokens[1:]))
        vector = [0.0] * self.dim
        for feature, weight in features:
            index = int(hashlib.md5(feature.encode()).hexdigest(), 16) % self.dim
            vector[index] += weight
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class OpenAIEmbedder:
    """OpenAI embeddings API-backed embedder."""

    def __init__(self, model_name: str = OPENAI_EMBEDDING_MODEL) -> None:
        from openai import OpenAI

        self.model_name = model_name
        self._backend_name = model_name
        self.client = OpenAI()

    def __call__(self, text: str) -> list[float]:
        response = self.client.embeddings.create(model=self.model_name, input=text)
        return [float(value) for value in response.data[0].embedding]


_mock_embed = MockEmbedder()
