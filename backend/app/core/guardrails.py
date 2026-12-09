"""Responsible AI guardrails: prevents collection or storage of sensitive PII."""

import re
from dataclasses import dataclass

# 12-digit Aadhaar pattern (e.g., 1234 5678 9012 or 1234-5678-9012 or 123456789012)
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
# Indian IFSC code pattern (e.g., SBIN0001234)
_IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", re.IGNORECASE)
# Bank account / OTP keywords near 4-18 digit numbers
_OTP_RE = re.compile(r"\b(?:otp|pin|cvv|mpin)\s*(?:is|:|=)?\s*\d{4,8}\b", re.IGNORECASE)
_BANK_ACC_RE = re.compile(
    r"\b(?:account|a/c|acc|bank)\s*(?:no|number|num)?\s*(?:is|:|=)?\s*\d{9,18}\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class GuardrailResult:
    sanitized_text: str
    pii_detected: bool
    warning_en: str = ""
    warning_hi: str = ""


def sanitize_user_input(text: str) -> GuardrailResult:
    """Detect and redact Aadhaar, OTP, IFSC, and bank account numbers from user text."""
    pii_found = False
    cleaned = text

    for pattern, replacement in (
        (_AADHAAR_RE, "[REDACTED_AADHAAR]"),
        (_IFSC_RE, "[REDACTED_IFSC]"),
        (_OTP_RE, "[REDACTED_OTP]"),
        (_BANK_ACC_RE, "[REDACTED_BANK_ACCOUNT]"),
    ):
        if pattern.search(cleaned):
            pii_found = True
            cleaned = pattern.sub(replacement, cleaned)

    if not pii_found:
        return GuardrailResult(sanitized_text=cleaned, pii_detected=False)

    return GuardrailResult(
        sanitized_text=cleaned,
        pii_detected=True,
        warning_en=(
            "Safety Notice: Never share your Aadhaar number, OTP, or bank account details here. "
            "I have hidden that information and will only guide you to official government portals."
        ),
        warning_hi=(
            "सुरक्षा सूचना: कृपया यहाँ अपना आधार नंबर, OTP या बैंक खाता विवरण साझा न करें। "
            "मैंने यह जानकारी छुपा दी है और मैं आपको केवल आधिकारिक सरकारी पोर्टल का मार्गदर्शन दूँगा।"
        ),
    )
