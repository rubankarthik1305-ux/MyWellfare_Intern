"""Async HTTP client for local IBM Granite models served via Ollama."""

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class OllamaClient:
    """Async wrapper around Ollama's REST API for IBM Granite chat & embeddings."""

    def __init__(self, base_url: str, chat_model: str, embed_model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.chat_model = chat_model
        self.embed_model = embed_model

    async def health_check(self) -> dict[str, Any]:
        """Check if Ollama is reachable and which Granite models are available."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [m.get("name", "") for m in resp.json().get("models", [])]
                return {
                    "ollama_connected": True,
                    "installed_models": models,
                    "chat_model_ready": any(
                        m == self.chat_model or m.startswith(f"{self.chat_model}:")
                        for m in models
                    ),
                    "embed_model_ready": any(
                        m == self.embed_model or m.startswith(f"{self.embed_model}:")
                        for m in models
                    ),
                }
        except httpx.HTTPError as exc:
            logger.warning("Ollama health check failed: %s", exc)
            return {
                "ollama_connected": False,
                "installed_models": [],
                "chat_model_ready": False,
                "embed_model_ready": False,
                "error": str(exc),
            }

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        format_json: bool = False,
    ) -> str:
        """Send a chat completion request to the local IBM Granite model."""
        payload: dict[str, Any] = {
            "model": self.chat_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if format_json:
            payload["format"] = "json"

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            return resp.json().get("message", {}).get("content", "").strip()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate vector embeddings using IBM Granite Embedding via Ollama."""
        if not texts:
            return []
        payload = {"model": self.embed_model, "input": texts}
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/api/embed", json=payload)
            resp.raise_for_status()
            return resp.json().get("embeddings", [])
