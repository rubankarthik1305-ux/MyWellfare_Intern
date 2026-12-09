"""Pydantic schemas for Worker Profiles, Eligibility, and Chat API."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

LanguageCode = Literal["en", "hi"]
OccupationType = Literal[
    "daily_wage",
    "artisan",
    "gig_delivery",
    "self_employed",
    "street_vendor",
    "domestic_worker",
    "construction",
    "agriculture",
    "other_informal",
]


class WorkerProfile(BaseModel):
    session_id: str
    name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=14, le=100)
    occupation: Optional[OccupationType] = None
    trade_detail: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    annual_income: Optional[int] = Field(default=None, ge=0)
    has_eshram: Optional[bool] = None
    preferred_language: LanguageCode = "en"


class WorkerProfileUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=14, le=100)
    occupation: Optional[OccupationType] = None
    trade_detail: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    annual_income: Optional[int] = Field(default=None, ge=0)
    has_eshram: Optional[bool] = None
    preferred_language: Optional[LanguageCode] = None


class EligibilityVerdict(BaseModel):
    scheme_id: str
    title: str
    title_hi: str
    category: str
    status: Literal["eligible", "needs_info", "not_eligible"]
    score: float
    reasons: list[str]
    missing_fields: list[str]
    benefits: list[str]
    required_documents: list[str]
    application_steps: list[str]
    official_url: str


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=2000)
    language: LanguageCode = "en"


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    language: LanguageCode
    pii_warning: Optional[str] = None
    profile: WorkerProfile
    recommendations: list[EligibilityVerdict]
    missing_profile_fields: list[str]
    sources_used: list[str]
