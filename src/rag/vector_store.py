import numpy as np
import faiss
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass
class SearchResult:
    id: int
    title: str
    text: str
    score: float


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1e-10
    return vectors / norms


class VectorStore:
    def __init__(self, dim: int):
        self.dim = dim
        self.index = faiss.IndexFlatIP(dim)
        self._metadata: list[dict] = []

    def add_text(
        self, item_id: int, title: str, text: str, embedding: list[float]
    ) -> int:
        vec = np.array([embedding], dtype="float32")
        vec = _normalize(vec)
        self.index.add(vec)
        self._metadata.append({"id": item_id, "title": title, "text": text})
        return item_id

    def add_many(self, items: list[tuple[int, str, str, list[float]]]) -> None:
        vectors = np.array([emb for _, _, _, emb in items], dtype="float32")
        vectors = _normalize(vectors)
        self.index.add(vectors)
        for item_id, title, text, _ in items:
            self._metadata.append({"id": item_id, "title": title, "text": text})

    def search(
        self, query_embedding: list[float], top_n: int = 3
    ) -> list[SearchResult]:
        if self.index.ntotal == 0:
            return []

        query = np.array([query_embedding], dtype="float32")
        query = _normalize(query)

        scores, indices = self.index.search(query, top_n)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # faiss returns -1 if fewer than top_n items exist
                continue
            meta = self._metadata[idx]
            results.append(
                SearchResult(
                    id=meta["id"],
                    title=meta["title"],
                    text=meta["text"],
                    score=float(score),
                )
            )
        return results

    def get_by_id(self, item_id: int) -> dict | None:
        for meta in self._metadata:
            if meta["id"] == item_id:
                return meta
        return None

    def has_title_prefix(self, prefix: str) -> bool:
        return any(meta["title"].startswith(prefix) for meta in self._metadata)

    def __len__(self) -> int:
        return self.index.ntotal

    def save(self, index_path: str, metadata_path: str) -> None:
        faiss.write_index(self.index, index_path)

        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(self._metadata, f, indent=2)

    @classmethod
    def load(
        cls,
        index_path: str,
        metadata_path: str,
    ) -> "VectorStore":

        index = faiss.read_index(index_path)

        store = cls(index.d)
        store.index = index

        with open(metadata_path, encoding="utf-8") as f:
            store._metadata = json.load(f)

        return store
