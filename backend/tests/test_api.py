"""Integration tests for FastAPI endpoints (with mocked Ollama responses)."""

from fastapi.testclient import TestClient

from app.main import app


def test_schemes_and_profile_endpoints(monkeypatch, tmp_path):
    with TestClient(app) as client:
        # 1. List schemes
        resp = client.get("/api/schemes")
        assert resp.status_code == 200
        schemes = resp.json()
        assert len(schemes) >= 8

        # 2. Update profile
        put_resp = client.put(
            "/api/profile/test-session-api",
            json={"age": 26, "occupation": "gig_delivery", "annual_income": 150000, "state": "Delhi"},
        )
        assert put_resp.status_code == 200
        assert put_resp.json()["occupation"] == "gig_delivery"

        # 3. Get deterministic recommendations
        rec_resp = client.get("/api/recommendations/test-session-api")
        assert rec_resp.status_code == 200
        recs = rec_resp.json()
        assert any(r["scheme_id"] == "eshram" and r["status"] == "eligible" for r in recs)
        assert any(r["scheme_id"] == "pm-mudra" and r["status"] == "eligible" for r in recs)


def test_chat_endpoint_with_pii_guardrail_and_mocked_granite(monkeypatch):
    async def fake_chat(messages, temperature=0.2, format_json=False):
        if format_json:
            return '{"age": 32, "occupation": "artisan", "trade_detail": "carpenter"}'
        return "You are eligible for PM Vishwakarma and e-Shram. Visit https://pmvishwakarma.gov.in"

    async def fake_embed(texts):
        return [[0.1] * 16 for _ in texts]

    with TestClient(app) as client:
        monkeypatch.setattr(app.state.ollama, "chat", fake_chat)
        monkeypatch.setattr(app.state.ollama, "embed", fake_embed)

        resp = client.post(
            "/api/chat",
            json={
                "session_id": "test-chat-1",
                "message": "I am a 32 year old carpenter, my Aadhaar is 1234 5678 9012",
                "language": "en",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["pii_warning"] is not None
        assert "Aadhaar" in data["pii_warning"]
        assert data["profile"]["occupation"] == "artisan"
        assert "PM Vishwakarma" in data["reply"]
