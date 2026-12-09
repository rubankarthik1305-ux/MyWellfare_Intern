"""Deterministic eligibility and recommendation engine for Indian welfare & job schemes."""

import json
from pathlib import Path
from typing import Any

from app.models.schemas import EligibilityVerdict, WorkerProfile

CORE_PROFILE_FIELDS = ("age", "occupation", "annual_income", "state")


class EligibilityEngine:
    """Evaluates worker eligibility using explicit, deterministic rules—never an LLM."""

    def __init__(self, schemes_path: Path) -> None:
        self.schemes_path = schemes_path
        self.schemes: list[dict[str, Any]] = self._load_schemes()

    def _load_schemes(self) -> list[dict[str, Any]]:
        with self.schemes_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def get_all_schemes(self) -> list[dict[str, Any]]:
        return self.schemes

    def get_missing_profile_fields(self, profile: WorkerProfile) -> list[str]:
        """Return core profile fields that are still missing."""
        missing: list[str] = []
        for field in CORE_PROFILE_FIELDS:
            if getattr(profile, field) is None:
                missing.append(field)
        return missing

    def evaluate(self, profile: WorkerProfile) -> list[EligibilityVerdict]:
        """Evaluate every scheme deterministically and return ranked verdicts."""
        verdicts: list[EligibilityVerdict] = []

        for scheme in self.schemes:
            rules = scheme.get("eligibility_rules", {})
            reasons: list[str] = []
            missing_fields: list[str] = []
            failed = False
            score = 0.5

            # 1. Age check
            min_age = rules.get("min_age")
            max_age = rules.get("max_age")
            if min_age is not None or max_age is not None:
                if profile.age is None:
                    missing_fields.append("age")
                else:
                    if min_age is not None and profile.age < min_age:
                        failed = True
                        reasons.append(f"Minimum age required is {min_age} (yours: {profile.age}).")
                    elif max_age is not None and profile.age > max_age:
                        failed = True
                        reasons.append(f"Maximum age limit is {max_age} (yours: {profile.age}).")
                    else:
                        score += 0.2
                        reasons.append(f"Age {profile.age} meets the {min_age}-{max_age} age requirement.")

            # 2. Occupation check
            allowed_occ = rules.get("occupations", [])
            if allowed_occ:
                if profile.occupation is None:
                    missing_fields.append("occupation")
                elif profile.occupation in allowed_occ:
                    score += 0.3
                    reasons.append(f"Occupation '{profile.occupation}' is covered.")
                else:
                    failed = True
                    reasons.append(
                        f"Designed for {', '.join(allowed_occ)}; your profile lists '{profile.occupation}'."
                    )

            # 3. Annual income check
            max_income = rules.get("max_annual_income")
            if max_income is not None:
                if profile.annual_income is None:
                    missing_fields.append("annual_income")
                elif profile.annual_income <= max_income:
                    score += 0.2
                    reasons.append(
                        f"Annual income Rs {profile.annual_income:,} is within the Rs {max_income:,} cap."
                    )
                else:
                    failed = True
                    reasons.append(
                        f"Annual income Rs {profile.annual_income:,} exceeds the Rs {max_income:,} limit."
                    )

            if failed:
                status = "not_eligible"
                score = 0.0
            elif missing_fields:
                status = "needs_info"
            else:
                status = "eligible"

            verdicts.append(
                EligibilityVerdict(
                    scheme_id=scheme["id"],
                    title=scheme["title"],
                    title_hi=scheme["title_hi"],
                    category=scheme["category"],
                    status=status,
                    score=round(min(score, 1.0), 2),
                    reasons=reasons or [rules.get("notes", "General informal-sector eligibility.")],
                    missing_fields=missing_fields,
                    benefits=scheme.get("benefits", []),
                    required_documents=scheme.get("required_documents", []),
                    application_steps=scheme.get("application_steps", []),
                    official_url=scheme["official_url"],
                )
            )

        # Rank: eligible first, then needs_info, then not_eligible; tie-break by score desc
        priority = {"eligible": 0, "needs_info": 1, "not_eligible": 2}
        verdicts.sort(key=lambda v: (priority[v.status], -v.score))
        return verdicts
