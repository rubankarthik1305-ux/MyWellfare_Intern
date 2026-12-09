"""Persistent pure-Python vector store + IBM Granite Embedding RAG engine."""

import json
import logging
import math
from pathlib import Path
from typing import Any

from app.services.ollama_client import OllamaClient

logger = logging.getLogger(__name__)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class RAGEngine:
    """Indexes verified scheme documents using IBM Granite embeddings and retrieves top matches."""

    def __init__(
        self,
        schemes_path: Path,
        persist_dir: str,
        ollama: OllamaClient,
    ) -> None:
        self.schemes_path = schemes_path
        self.ollama = ollama
        self.persist_path = Path(persist_dir) / "vector_index.json"
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        with self.schemes_path.open("r", encoding="utf-8") as f:
            self._schemes: list[dict[str, Any]] = json.load(f)
        self._records: list[dict[str, Any]] = self._load_index()

    def _load_index(self) -> list[dict[str, Any]]:
        if self.persist_path.exists():
            try:
                with self.persist_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return data
            except Exception as exc:
                logger.warning("Failed to load vector index, rebuilding: %s", exc)
        return []

    def _save_index(self) -> None:
        with self.persist_path.open("w", encoding="utf-8") as f:
            json.dump(self._records, f, ensure_ascii=False)

    def count(self) -> int:
        return len(self._records)

    @staticmethod
    def _scheme_to_document(scheme: dict[str, Any]) -> str:
        benefits = "; ".join(scheme.get("benefits", []))
        steps = " | ".join(scheme.get("application_steps", []))
        notes = scheme.get("eligibility_rules", {}).get("notes", "")
        return (
            f"Title: {scheme['title']} ({scheme['title_hi']})\n"
            f"Category: {scheme['category']}\n"
            f"Ministry: {scheme['ministry']}\n"
            f"Summary: {scheme['summary']}\n"
            f"Eligibility: {notes}\n"
            f"Benefits: {benefits}\n"
            f"Steps: {steps}\n"
            f"Official URL: {scheme['official_url']}"
        )

    async def ensure_indexed(self) -> int:
        """Index all schemes with IBM Granite embeddings if not already indexed."""
        if len(self._records) >= len(self._schemes):
            return len(self._records)

        docs = [self._scheme_to_document(s) for s in self._schemes]
        try:
            embeddings = await self.ollama.embed(docs)
            if len(embeddings) == len(self._schemes):
                self._records = [
                    {
                        "id": s["id"],
                        "document": doc,
                        "embedding": emb,
                        "metadata": {
                            "scheme_id": s["id"],
                            "title": s["title"],
                            "category": s["category"],
                            "official_url": s["official_url"],
                        },
                    }
                    for s, doc, emb in zip(self._schemes, docs, embeddings)
                ]
                self._save_index()
                logger.info("Indexed %d schemes using Granite embeddings.", len(self._records))
        except Exception as exc:
            logger.warning("Could not generate Granite embeddings during startup: %s", exc)
        return len(self._records)

    async def _normalize_query_to_english(self, query: str) -> str:
        """Normalize Hindi/Hinglish queries to English for Granite embedding retrieval."""
        if all(ord(ch) < 128 for ch in query):
            return query
        try:
            translated = await self.ollama.chat(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Translate the user's query into concise English keywords/sentences "
                            "for searching Indian government schemes, skill courses, or jobs. "
                            "Output only the English translation."
                        ),
                    },
                    {"role": "user", "content": query},
                ],
                temperature=0.0,
            )
            return translated or query
        except Exception:
            return query

    async def retrieve(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        """Retrieve top-k relevant scheme documents using Granite embeddings or fallback."""
        await self.ensure_indexed()

        if self._records:
            try:
                norm_query = await self._normalize_query_to_english(query)
                query_embs = await self.ollama.embed([norm_query])
                if query_embs:
                    q_emb = query_embs[0]
                    scored_vecs = [
                        (
                            _cosine_similarity(q_emb, rec["embedding"]),
                            {"document": rec["document"], "metadata": rec["metadata"]},
                        )
                        for rec in self._records
                    ]
                    scored_vecs.sort(key=lambda item: item[0], reverse=True)
                    return [item[1] for item in scored_vecs[:top_k]]
            except Exception as exc:
                logger.warning("Vector retrieval failed, using keyword fallback: %s", exc)

        # Deterministic keyword fallback if Ollama is offline
        q_lower = query.lower()
        scored: list[tuple[int, dict[str, Any]]] = []
        for s in self._schemes:
            doc = self._scheme_to_document(s)
            score = sum(1 for word in q_lower.split() if len(word) > 2 and word in doc.lower())
            scored.append(
                (
                    score,
                    {
                        "document": doc,
                        "metadata": {
                            "scheme_id": s["id"],
                            "title": s["title"],
                            "official_url": s["official_url"],
                        },
                    },
                )
            )
        scored.sort(key=lambda item: item[0], reverse=True)
        return [item[1] for item in scored[:top_k]]
