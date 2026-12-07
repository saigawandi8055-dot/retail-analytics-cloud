from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import httpx
from app.core.config import settings


@dataclass
class ProviderResult:
    ok: bool
    provider: str
    model: str
    text: str = ""
    error: str = ""
    retryable: bool = False


class BaseAIProvider:
    name: str = "base"

    def is_configured(self) -> bool:
        raise NotImplementedError

    async def generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> ProviderResult:
        raise NotImplementedError


class GeminiProvider(BaseAIProvider):
    name = "gemini"

    def is_configured(self) -> bool:
        return bool(settings.GEMINI_API_KEY.strip())

    async def generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=settings.GEMINI_MODEL,
                error="GEMINI_API_KEY is not configured.",
            )

        contents: List[Dict[str, Any]] = []
        for m in messages:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": contents,
        }

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return ProviderResult(
                            ok=True,
                            provider=self.name,
                            model=settings.GEMINI_MODEL,
                            text=text,
                        )
                return ProviderResult(
                    ok=False,
                    provider=self.name,
                    model=settings.GEMINI_MODEL,
                    error="Gemini returned an empty response.",
                    retryable=True,
                )
            retryable = resp.status_code in (429, 500, 502, 503, 504)
            reason = "Quota or rate limit reached" if resp.status_code == 429 else f"HTTP {resp.status_code}"
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=settings.GEMINI_MODEL,
                error=f"Gemini error: {reason}",
                retryable=retryable,
            )
        except httpx.TimeoutException:
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=settings.GEMINI_MODEL,
                error="Gemini request timed out.",
                retryable=True,
            )
        except Exception as exc:
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=settings.GEMINI_MODEL,
                error=f"Gemini connection error: {type(exc).__name__}",
                retryable=True,
            )


class OpenAICompatibleProvider(BaseAIProvider):
    def __init__(self, name: str, api_url: str, api_key: str, model: str):
        self.name = name
        self.api_url = api_url
        self.api_key = api_key
        self.model = model

    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    async def generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=self.model,
                error=f"{self.name.upper()}_API_KEY is not configured.",
            )

        chat_messages = [{"role": "system", "content": system_instruction}] + [
            {"role": m["role"], "content": m["content"]} for m in messages
        ]

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(
                    self.api_url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": chat_messages,
                        "temperature": 0.4,
                    },
                )
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    text = (choices[0].get("message", {}).get("content") or "").strip()
                    if text:
                        return ProviderResult(
                            ok=True,
                            provider=self.name,
                            model=self.model,
                            text=text,
                        )
                return ProviderResult(
                    ok=False,
                    provider=self.name,
                    model=self.model,
                    error=f"{self.name} returned an empty response.",
                    retryable=True,
                )
            retryable = resp.status_code in (429, 500, 502, 503, 504)
            reason = "Quota or rate limit reached" if resp.status_code == 429 else f"HTTP {resp.status_code}"
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=self.model,
                error=f"{self.name} error: {reason}",
                retryable=retryable,
            )
        except httpx.TimeoutException:
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=self.model,
                error=f"{self.name} request timed out.",
                retryable=True,
            )
        except Exception as exc:
            return ProviderResult(
                ok=False,
                provider=self.name,
                model=self.model,
                error=f"{self.name} connection error: {type(exc).__name__}",
                retryable=True,
            )


def get_provider_chain() -> List[BaseAIProvider]:
    registry: Dict[str, BaseAIProvider] = {
        "gemini": GeminiProvider(),
        "groq": OpenAICompatibleProvider(
            name="groq",
            api_url="https://api.groq.com/openai/v1/chat/completions",
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL,
        ),
        "openai": OpenAICompatibleProvider(
            name="openai",
            api_url="https://api.openai.com/v1/chat/completions",
            api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
        ),
    }

    order = [settings.AI_PRIMARY_PROVIDER.lower(), settings.AI_SECONDARY_PROVIDER.lower()]
    for name in ("gemini", "groq", "openai"):
        if name not in order:
            order.append(name)

    return [registry[name] for name in order if name in registry]
