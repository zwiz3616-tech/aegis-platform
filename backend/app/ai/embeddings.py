"""Embedding provider abstraction for the RAG pipeline.

Anthropic does not expose a native embeddings endpoint, so the pluggable
provider defaults to Voyage AI (Anthropic's recommended embedding partner)
when VOYAGE_API_KEY is configured. With no key configured, it falls back to
a deterministic local hashing embedding so uploads/search still work
end-to-end in dev/demo — this fallback is NOT semantically meaningful and is
labeled as such in `Document.error`/status metadata, never presented as real
semantic search.
"""

import hashlib
import os

EMBEDDING_DIM = 1536


class EmbeddingProvider:
    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


class VoyageEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str = "voyage-3"):
        import voyageai  # imported lazily so the dependency is optional

        self.client = voyageai.AsyncClient(api_key=api_key)
        self.model = model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        result = await self.client.embed(texts, model=self.model, output_dimension=EMBEDDING_DIM)
        return result.embeddings


class LocalHashEmbeddingProvider(EmbeddingProvider):
    """Deterministic, dependency-free fallback. NOT semantic — only used when
    no real embedding provider is configured, so the RAG pipeline still runs
    end-to-end without an extra paid API key in dev/demo environments."""

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._hash_vector(t) for t in texts]

    @staticmethod
    def _hash_vector(text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIM
        tokens = text.lower().split()
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for i in range(0, len(digest), 2):
                idx = int.from_bytes(digest[i : i + 2], "big") % EMBEDDING_DIM
                vector[idx] += 1.0
        norm = sum(v * v for v in vector) ** 0.5
        if norm:
            vector = [v / norm for v in vector]
        return vector


def get_embedding_provider() -> tuple[EmbeddingProvider, bool]:
    """Returns (provider, is_semantic)."""
    api_key = os.environ.get("VOYAGE_API_KEY", "")
    if api_key:
        return VoyageEmbeddingProvider(api_key), True
    return LocalHashEmbeddingProvider(), False
