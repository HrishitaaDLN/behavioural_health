"""ChromaDB vector store for semantic program retrieval."""
from __future__ import annotations

import logging
from typing import Any

import chromadb
from chromadb.utils import embedding_functions
from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def build_embed_text(program: dict[str, Any]) -> str:
    """Combine description + structured fields into one embeddable document."""
    parts = [
        f"Program: {program.get('name', '')}",
        f"Description: {program.get('description', '')}",
        f"Location: {program.get('city', '')}, {program.get('state', '')} {program.get('zip', '')}",
        f"Services: {', '.join(program.get('service_types') or [])}",
        f"Populations: {', '.join(program.get('populations_served') or [])}",
        f"Substances treated: {', '.join(program.get('substances_treated') or [])}",
        f"Insurance: {', '.join(program.get('insurance_accepted') or [])}",
        f"Languages: {', '.join(program.get('languages') or [])}",
        f"Hours: {program.get('hours', '')}",
    ]
    if program.get("notes"):
        parts.append(f"Notes: {program['notes']}")
    return "\n".join(parts)


class OpenAIEmbeddingFunction(embedding_functions.EmbeddingFunction):
    """Thin wrapper so Chroma uses OpenAI embeddings from env config."""

    def __init__(self, api_key: str, model: str):
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def __call__(self, input: list[str]) -> list[list[float]]:
        if not input:
            return []
        response = self._client.embeddings.create(model=self._model, input=input)
        # Preserve order by index
        sorted_data = sorted(response.data, key=lambda d: d.index)
        return [item.embedding for item in sorted_data]


class ChromaService:
    def __init__(self) -> None:
        self._client: chromadb.ClientAPI | None = None
        self._collection = None

    def _ensure_client(self) -> None:
        if self._client is not None:
            return
        self._client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        if not settings.openai_api_key:
            logger.warning(
                "OPENAI_API_KEY not set — Chroma will use default embedding function. "
                "Set the key for production-quality retrieval."
            )
            ef = embedding_functions.DefaultEmbeddingFunction()
        else:
            ef = OpenAIEmbeddingFunction(
                api_key=settings.openai_api_key,
                model=settings.openai_embedding_model,
            )
        self._collection = self._client.get_or_create_collection(
            name=settings.chroma_collection_name,
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def collection(self):
        self._ensure_client()
        return self._collection

    def reset_collection(self) -> None:
        self._ensure_client()
        assert self._client is not None
        try:
            self._client.delete_collection(settings.chroma_collection_name)
        except Exception:
            pass
        self._collection = None
        self._ensure_client()

    def index_programs(self, programs: list[dict[str, Any]], reset: bool = True) -> int:
        """Index programs into Chroma. Returns count indexed."""
        if reset:
            self.reset_collection()
        if not programs:
            return 0

        ids = [str(p["id"]) for p in programs]
        documents = [build_embed_text(p) for p in programs]
        metadatas = [
            {
                "program_id": int(p["id"]),
                "name": p["name"],
                "city": p["city"],
                "state": p["state"],
                "service_types": ",".join(p.get("service_types") or []),
                "insurance": ",".join(p.get("insurance_accepted") or []),
                "languages": ",".join(p.get("languages") or []),
            }
            for p in programs
        ]

        # Batch to avoid payload limits
        batch_size = 20
        for i in range(0, len(ids), batch_size):
            self.collection.add(
                ids=ids[i : i + batch_size],
                documents=documents[i : i + batch_size],
                metadatas=metadatas[i : i + batch_size],
            )
        return len(ids)

    def semantic_search(
        self,
        query: str,
        n_results: int = 20,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return Chroma hits with program_id and distance."""
        kwargs: dict[str, Any] = {
            "query_texts": [query],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where
        results = self.collection.query(**kwargs)
        hits: list[dict[str, Any]] = []
        if not results or not results.get("ids") or not results["ids"][0]:
            return hits
        for idx, doc_id in enumerate(results["ids"][0]):
            meta = results["metadatas"][0][idx] if results.get("metadatas") else {}
            dist = results["distances"][0][idx] if results.get("distances") else 1.0
            hits.append(
                {
                    "program_id": int(meta.get("program_id", doc_id)),
                    "distance": float(dist),
                    "similarity": 1.0 - float(dist),  # cosine distance → similarity
                    "document": results["documents"][0][idx] if results.get("documents") else "",
                    "metadata": meta,
                }
            )
        return hits


chroma_service = ChromaService()
