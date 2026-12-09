"""FastAPI route handlers for KaamSaathi AI."""

from fastapi import APIRouter, Request

from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    EligibilityVerdict,
    WorkerProfile,
    WorkerProfileUpdate,
)

router = APIRouter(prefix="/api", tags=["kaamsaathi"])


@router.get("/health")
async def health_check(request: Request) -> dict:
    ollama_status = await request.app.state.ollama.health_check()
    rag_count = request.app.state.rag.count()
    return {
        "status": "ok",
        "ollama": ollama_status,
        "indexed_schemes": rag_count,
    }


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    return await request.app.state.mentor.handle_chat(
        session_id=payload.session_id,
        raw_message=payload.message,
        language=payload.language,
    )


@router.get("/profile/{session_id}", response_model=WorkerProfile)
async def get_profile(session_id: str, request: Request) -> WorkerProfile:
    return request.app.state.store.get_profile(session_id)


@router.put("/profile/{session_id}", response_model=WorkerProfile)
async def update_profile(
    session_id: str, updates: WorkerProfileUpdate, request: Request
) -> WorkerProfile:
    current = request.app.state.store.get_profile(session_id)
    merged_data = current.model_dump()
    for key, val in updates.model_dump(exclude_unset=True).items():
        merged_data[key] = val
    updated = WorkerProfile(**merged_data)
    return request.app.state.store.upsert_profile(updated)


@router.get("/recommendations/{session_id}", response_model=list[EligibilityVerdict])
async def get_recommendations(session_id: str, request: Request) -> list[EligibilityVerdict]:
    profile = request.app.state.store.get_profile(session_id)
    return request.app.state.eligibility.evaluate(profile)


@router.get("/schemes")
async def list_schemes(request: Request) -> list[dict]:
    return request.app.state.eligibility.get_all_schemes()
