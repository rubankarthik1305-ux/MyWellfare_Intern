"""Verify local Ollama server connectivity and IBM Granite model availability."""

import sys
from pathlib import Path

import httpx

# Ensure backend/ is on sys.path when executed directly
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings


def check_ollama_and_granite() -> int:
    settings = get_settings()
    base_url = settings.ollama_base_url.rstrip("/")

    print(f"Checking Ollama server at: {base_url}")
    try:
        resp = httpx.get(f"{base_url}/api/tags", timeout=5.0)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"[FAIL] Could not connect to Ollama at {base_url}: {exc}")
        print("Tip: Start Ollama (e.g., open the Ollama app or run 'ollama serve').")
        return 1

    models = [m.get("name", "") for m in resp.json().get("models", [])]
    print(f"[OK] Ollama is running. Installed models: {models or ['<none>']}")

    required = [settings.granite_chat_model, settings.granite_embed_model]
    missing = [
        req for req in required
        if not any(m == req or m.startswith(f"{req}:") for m in models)
    ]

    if missing:
        print(f"[WARN] Missing required Granite models: {missing}")
        for model in missing:
            print(f"       Run: ollama pull {model}")
        return 2

    print("[OK] Testing Granite chat generation...")
    chat_payload = {
        "model": settings.granite_chat_model,
        "prompt": "Reply with exactly: GRANITE_OK",
        "stream": False,
    }
    chat_resp = httpx.post(f"{base_url}/api/generate", json=chat_payload, timeout=60.0)
    chat_resp.raise_for_status()
    reply = chat_resp.json().get("response", "").strip()
    print(f"[OK] Chat model response: {reply}")

    print("[OK] Testing Granite embeddings...")
    embed_payload = {
        "model": settings.granite_embed_model,
        "input": "e-Shram card registration for daily wage workers",
    }
    embed_resp = httpx.post(f"{base_url}/api/embed", json=embed_payload, timeout=30.0)
    embed_resp.raise_for_status()
    embeddings = embed_resp.json().get("embeddings", [])
    dim = len(embeddings[0]) if embeddings else 0
    print(f"[OK] Embedding generated successfully (dimension: {dim}).")

    print("\nMilestone 1 verification PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(check_ollama_and_granite())
