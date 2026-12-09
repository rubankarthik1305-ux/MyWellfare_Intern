"""FastAPI application entry point for KaamSaathi AI."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.db.sqlite_store import SQLiteStore
from app.services.eligibility_engine import EligibilityEngine
from app.services.mentor_service import MentorService
from app.services.ollama_client import OllamaClient
from app.services.rag_engine import RAGEngine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMES_PATH = PROJECT_ROOT / "data" / "schemes.json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    store = SQLiteStore(settings.database_url)
    ollama = OllamaClient(
        base_url=settings.ollama_base_url,
        chat_model=settings.granite_chat_model,
        embed_model=settings.granite_embed_model,
    )
    eligibility = EligibilityEngine(SCHEMES_PATH)
    rag = RAGEngine(
        schemes_path=SCHEMES_PATH,
        persist_dir=settings.chroma_persist_dir,
        ollama=ollama,
    )
    await rag.ensure_indexed()

    app.state.store = store
    app.state.ollama = ollama
    app.state.eligibility = eligibility
    app.state.rag = rag
    app.state.mentor = MentorService(
        store=store,
        ollama=ollama,
        rag=rag,
        eligibility=eligibility,
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        lifespan=lifespan,
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
