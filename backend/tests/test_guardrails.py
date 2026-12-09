"""Unit tests for Responsible AI PII guardrails."""

from app.core.guardrails import sanitize_user_input


def test_clean_input_passes_unchanged():
    res = sanitize_user_input("I am a 28 year old electrician from Pune.")
    assert res.pii_detected is False
    assert res.sanitized_text == "I am a 28 year old electrician from Pune."


def test_aadhaar_number_is_redacted():
    res = sanitize_user_input("My Aadhaar is 1234 5678 9012 please check.")
    assert res.pii_detected is True
    assert "1234" not in res.sanitized_text
    assert "[REDACTED_AADHAAR]" in res.sanitized_text
    assert "Aadhaar" in res.warning_en


def test_otp_and_ifsc_are_redacted():
    res = sanitize_user_input("My OTP is 482910 and IFSC is SBIN0001234.")
    assert res.pii_detected is True
    assert "482910" not in res.sanitized_text
    assert "SBIN0001234" not in res.sanitized_text
    assert "[REDACTED_OTP]" in res.sanitized_text
    assert "[REDACTED_IFSC]" in res.sanitized_text
