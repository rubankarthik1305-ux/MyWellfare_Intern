"""Main AI Job Mentor orchestrator combining Guardrails, Granite, Eligibility, and RAG."""

import json
import logging
from typing import Any

from app.core.guardrails import sanitize_user_input
from app.db.sqlite_store import SQLiteStore
from app.models.schemas import ChatResponse, LanguageCode, WorkerProfile
from app.services.eligibility_engine import EligibilityEngine
from app.services.ollama_client import OllamaClient
from app.services.rag_engine import RAGEngine

logger = logging.getLogger(__name__)

VALID_OCCUPATIONS = {
    "daily_wage",
    "artisan",
    "gig_delivery",
    "self_employed",
    "street_vendor",
    "domestic_worker",
    "construction",
    "agriculture",
    "other_informal",
}


class MentorService:
    """Coordinates PII safety, profile extraction, deterministic eligibility, and RAG."""

    def __init__(
        self,
        store: SQLiteStore,
        ollama: OllamaClient,
        rag: RAGEngine,
        eligibility: EligibilityEngine,
    ) -> None:
        self.store = store
        self.ollama = ollama
        self.rag = rag
        self.eligibility = eligibility

    async def _extract_profile_updates(
        self, message: str, current: WorkerProfile
    ) -> WorkerProfile:
        """Use IBM Granite 3.3 in JSON mode to extract any new profile details."""
        prompt = (
            "Extract worker profile fields mentioned in the user message. "
            "Return ONLY a JSON object with optional keys: "
            "name (string|null), age (integer|null), occupation (one of: "
            "daily_wage, artisan, gig_delivery, self_employed, street_vendor, "
            "domestic_worker, construction, agriculture, other_informal, or null), "
            "trade_detail (string|null), state (string|null), city (string|null), "
            "annual_income (integer in INR|null), has_eshram (boolean|null). "
            "If a field is not mentioned, set it to null. Never invent values."
        )
        try:
            raw = await self.ollama.chat(
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": message},
                ],
                temperature=0.0,
                format_json=True,
            )
            data: dict[str, Any] = json.loads(raw)
        except Exception as exc:
            logger.debug("Profile extraction skipped/failed: %s", exc)
            return current

        updated = current.model_copy()
        if isinstance(data.get("name"), str) and data["name"].strip():
            updated.name = data["name"].strip()
        if isinstance(data.get("age"), int) and 14 <= data["age"] <= 100:
            updated.age = data["age"]
        if data.get("occupation") in VALID_OCCUPATIONS:
            updated.occupation = data["occupation"]
        if isinstance(data.get("trade_detail"), str) and data["trade_detail"].strip():
            updated.trade_detail = data["trade_detail"].strip()
        if isinstance(data.get("state"), str) and data["state"].strip():
            updated.state = data["state"].strip()
        if isinstance(data.get("city"), str) and data["city"].strip():
            updated.city = data["city"].strip()
        if isinstance(data.get("annual_income"), int) and data["annual_income"] >= 0:
            updated.annual_income = data["annual_income"]
        if isinstance(data.get("has_eshram"), bool):
            updated.has_eshram = data["has_eshram"]

        return self.store.upsert_profile(updated)

    async def handle_chat(
        self, session_id: str, raw_message: str, language: LanguageCode
    ) -> ChatResponse:
        # 1. Responsible AI PII Guardrail
        guard = sanitize_user_input(raw_message)
        clean_message = guard.sanitized_text
        pii_warning = (
            (guard.warning_hi if language == "hi" else guard.warning_en)
            if guard.pii_detected
            else None
        )

        # 2. Load & update profile
        profile = self.store.get_profile(session_id)
        if profile.preferred_language != language:
            profile.preferred_language = language
            profile = self.store.upsert_profile(profile)

        profile = await self._extract_profile_updates(clean_message, profile)
        self.store.add_message(session_id, "user", clean_message)

        # 3. Deterministic Eligibility Rules
        verdicts = self.eligibility.evaluate(profile)
        missing_fields = self.eligibility.get_missing_profile_fields(profile)

        # 4. Semantic RAG Retrieval
        rag_hits = await self.rag.retrieve(clean_message, top_k=4)
        context_blocks = "\n\n---\n\n".join(hit["document"] for hit in rag_hits)
        sources_used = [
            hit["metadata"].get("official_url", "")
            for hit in rag_hits
            if hit.get("metadata", {}).get("official_url")
        ]

        top_verdicts_summary = "\n".join(
            f"- {v.title}: status={v.status}, reasons={'; '.join(v.reasons)}, url={v.official_url}"
            for v in verdicts[:4]
        )

        # 5. Grounded IBM Granite Response Generation
        lang_instruction = (
            "Respond in simple, respectful, easy-to-understand Hindi (Devanagari script)."
            if language == "hi"
            else "Respond in simple, clear, respectful English."
        )
        system_prompt = (
            "You are MyWelfare, a helpful Job & Welfare Mentor for informal workers in India.\n"
            f"{lang_instruction}\n"
            "STRICT RULES:\n"
            "1. Only state scheme benefits, eligibility rules, and official URLs present in the VERIFIED CONTEXT or DETERMINISTIC ELIGIBILITY below. Never invent benefits or links.\n"
            "2. Never ask for Aadhaar numbers, OTPs, or bank account numbers.\n"
            "3. Keep answers practical: list matching schemes/courses/jobs, why they qualify, and clear next steps.\n"
            "4. If important profile details are missing (see MISSING FIELDS), politely ask 1-2 short questions to narrow down eligibility.\n\n"
            f"WORKER PROFILE:\n{profile.model_dump_json()}\n\n"
            f"MISSING FIELDS: {', '.join(missing_fields) if missing_fields else 'None'}\n\n"
            f"DETERMINISTIC ELIGIBILITY:\n{top_verdicts_summary}\n\n"
            f"VERIFIED CONTEXT:\n{context_blocks}"
        )

        history = self.store.get_recent_messages(session_id, limit=6)
        messages = [{"role": "system", "content": system_prompt}, *history]

        try:
            reply = await self.ollama.chat(messages=messages, temperature=0.2)
        except Exception as exc:
            logger.error("Granite chat generation failed: %s", exc)
            top_names = ", ".join(
                v.title_hi if language == "hi" else v.title for v in verdicts[:3]
            )
            if language == "hi":
                reply = (
                    f"स्थानीय IBM Granite मॉडल से संपर्क नहीं हो सका ({exc})। "
                    f"हालांकि, आपके विवरण के आधार पर ये प्रमुख योजनाएं/विकल्प उपलब्ध हैं: {top_names}। "
                    "कृपया नीचे दिए गए कार्ड में पात्रता और आवेदन चरण देखें।"
                )
            else:
                reply = (
                    f"Could not reach local IBM Granite model ({exc}). "
                    f"Based on our deterministic rule engine, top options for you include: {top_names}. "
                    "Please check the scheme cards for eligibility details and official links."
                )

        self.store.add_message(session_id, "assistant", reply)

        return ChatResponse(
            session_id=session_id,
            reply=reply,
            language=language,
            pii_warning=pii_warning,
            profile=profile,
            recommendations=verdicts,
            missing_profile_fields=missing_fields,
            sources_used=list(dict.fromkeys(sources_used)),
        )
