import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings  # noqa: E402
from app.services import ai_assistant  # noqa: E402
from app.services.ai_providers import BaseAIProvider, ProviderResult  # noqa: E402


class FakeProvider(BaseAIProvider):
    def __init__(self, name: str, configured: bool, result: ProviderResult):
        self.name = name
        self._configured = configured
        self._result = result
        self.calls = 0

    def is_configured(self) -> bool:
        return self._configured

    async def generate(self, system_instruction, messages, timeout):
        self.calls += 1
        return self._result


def _sample_df():
    return pd.DataFrame([
        {"Order Date": "2025-01-10", "Category": "Technology", "Region": "West", "Sales": 1000.0, "Profit": 250.0, "Customer ID": "C1"},
        {"Order Date": "2025-02-10", "Category": "Furniture", "Region": "East", "Sales": 400.0, "Profit": 50.0, "Customer ID": "C2"},
    ])


def test_general_question_uses_primary_provider_without_dataset(monkeypatch):
    gemini = FakeProvider("gemini", True, ProviderResult(ok=True, provider="gemini", model="gemini-2.0-flash", text="K-Means partitions data into K clusters."))
    groq = FakeProvider("groq", True, ProviderResult(ok=True, provider="groq", model="llama-3.3-70b-versatile", text="Groq answer"))
    monkeypatch.setattr(ai_assistant, "get_provider_chain", lambda: [gemini, groq])

    res = asyncio.run(ai_assistant.generate_assistant_response("Explain K-Means clustering"))
    assert res["provider"] == "gemini"
    assert res["fallback_used"] is False
    assert res["used_dataset_context"] is False
    assert gemini.calls == 1
    assert groq.calls == 0


def test_dataset_question_injects_verified_context(monkeypatch):
    captured = {}

    class InspectProvider(FakeProvider):
        async def generate(self, system_instruction, messages, timeout):
            captured["system"] = system_instruction
            return await super().generate(system_instruction, messages, timeout)

    gemini = InspectProvider("gemini", True, ProviderResult(ok=True, provider="gemini", model="gemini-2.0-flash", text="Technology leads with $1,000."))
    monkeypatch.setattr(ai_assistant, "get_provider_chain", lambda: [gemini])

    col_map = {"Order Date": "order_date", "Category": "category", "Region": "region", "Sales": "sales", "Profit": "profit", "Customer ID": "customer_id"}
    res = asyncio.run(ai_assistant.generate_assistant_response("Which category generates the highest revenue?", df=_sample_df(), col_map=col_map))
    assert res["used_dataset_context"] is True
    assert "VERIFIED DATASET CONTEXT" in captured["system"]
    assert "Technology" in captured["system"]


def test_provider_fallback_on_quota_or_error(monkeypatch):
    gemini = FakeProvider("gemini", True, ProviderResult(ok=False, provider="gemini", model="gemini-2.0-flash", error="Gemini error: Quota or rate limit reached", retryable=True))
    groq = FakeProvider("groq", True, ProviderResult(ok=True, provider="groq", model="llama-3.3-70b-versatile", text="Answered by Groq fallback."))
    monkeypatch.setattr(ai_assistant, "get_provider_chain", lambda: [gemini, groq])

    res = asyncio.run(ai_assistant.generate_assistant_response("Write a Python hello world"))
    assert res["provider"] == "groq"
    assert res["fallback_used"] is True
    assert "Groq fallback" in res["answer"]


def test_missing_api_keys_does_not_simulate_ai(monkeypatch):
    gemini = FakeProvider("gemini", False, ProviderResult(ok=False, provider="gemini", model="gemini-2.0-flash"))
    groq = FakeProvider("groq", False, ProviderResult(ok=False, provider="groq", model="llama-3.3-70b-versatile"))
    monkeypatch.setattr(ai_assistant, "get_provider_chain", lambda: [gemini, groq])

    res = asyncio.run(ai_assistant.generate_assistant_response("What is quantum computing?"))
    assert res["mode"] == "no_provider_configured"
    assert res["general_ai_available"] is False
    assert "GEMINI_API_KEY" in res["answer"]


def test_all_providers_fail_reports_unavailable(monkeypatch):
    gemini = FakeProvider("gemini", True, ProviderResult(ok=False, provider="gemini", model="gemini-2.0-flash", error="Gemini request timed out."))
    groq = FakeProvider("groq", True, ProviderResult(ok=False, provider="groq", model="llama-3.3-70b-versatile", error="groq error: HTTP 503"))
    monkeypatch.setattr(ai_assistant, "get_provider_chain", lambda: [gemini, groq])

    res = asyncio.run(ai_assistant.generate_assistant_response("Explain recursion"))
    assert res["mode"] == "provider_unavailable"
    assert res["general_ai_available"] is False
    assert "timed out" in res["answer"]


def test_ai_usage_limit_enforced(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app

    monkeypatch.setattr(settings, "AI_GUEST_MAX_MESSAGES_PER_HOUR", 2)
    gemini = FakeProvider("gemini", True, ProviderResult(ok=True, provider="gemini", model="gemini-2.0-flash", text="OK"))
    monkeypatch.setattr(ai_assistant, "get_provider_chain", lambda: [gemini])

    with TestClient(app) as client:
        guest = client.post("/api/auth/guest").json()
        headers = {"Authorization": f"Bearer {guest['access_token']}"}
        assert client.post("/api/assistant/chat", headers=headers, json={"question": "Hi 1"}).status_code == 200
        assert client.post("/api/assistant/chat", headers=headers, json={"question": "Hi 2"}).status_code == 200
        r3 = client.post("/api/assistant/chat", headers=headers, json={"question": "Hi 3"})
        assert r3.status_code == 429
