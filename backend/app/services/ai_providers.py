import asyncio
import json
import logging
import random
import time
from dataclasses import dataclass
from typing import Any, AsyncGenerator, Dict, List, Optional
import httpx
from app.core.config import settings

logger = logging.getLogger("retail_analytics.ai")

HEALTH_CACHE_TTL_SECONDS = 60.0
_health_cache: Dict[str, Dict[str, Any]] = {}
_async_client: Optional[httpx.AsyncClient] = None


def get_async_client() -> httpx.AsyncClient:
    global _async_client
    if _async_client is None or _async_client.is_closed:
        _async_client = httpx.AsyncClient(
            timeout=httpx.Timeout(
                timeout=settings.AI_TIMEOUT_SECONDS,
                connect=8.0,
                read=settings.AI_TIMEOUT_SECONDS,
                write=10.0,
                pool=5.0,
            ),
            limits=httpx.Limits(
                max_keepalive_connections=20,
                max_connections=50,
                keepalive_expiry=60.0,
            ),
        )
    return _async_client


async def close_async_client() -> None:
    global _async_client
    if _async_client is not None and not _async_client.is_closed:
        await _async_client.aclose()
        _async_client = None


def record_provider_runtime_status(provider_name: str, ok: bool, model: str, error: str = "") -> None:
    _health_cache[provider_name] = {
        "configured": True,
        "available": ok,
        "status": "available" if ok else "unavailable",
        "model": model,
        "error": error,
        "checked_at": time.time(),
    }


def _extract_error_detail(resp: httpx.Response, provider_name: str) -> str:
    try:
        data = resp.json()
        err = data.get("error")
        if isinstance(err, dict) and err.get("message"):
            msg = str(err["message"]).strip()
            return f"{provider_name} HTTP {resp.status_code}: {msg[:180]}"
        if isinstance(err, str):
            return f"{provider_name} HTTP {resp.status_code}: {err[:180]}"
    except Exception:
        pass
    if resp.status_code == 429:
        return f"{provider_name}: Quota or rate limit reached (HTTP 429)"
    if resp.status_code in (401, 403):
        return f"{provider_name}: Authentication failed (HTTP {resp.status_code})"
    if resp.status_code == 404:
        return f"{provider_name}: Model or endpoint not found (HTTP 404)"
    return f"{provider_name}: HTTP {resp.status_code}"


def _is_retryable_status(status_code: int) -> bool:
    return status_code in (408, 429, 500, 502, 503, 504)


def _backoff_delay(attempt: int) -> float:
    return 0.35 * (2 ** attempt) + random.uniform(0.05, 0.25)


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
    model: str = ""

    def is_configured(self) -> bool:
        raise NotImplementedError

    async def check_health(self, force: bool = False) -> Dict[str, Any]:
        raise NotImplementedError

    async def generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> ProviderResult:
        raise NotImplementedError

    async def stream_generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        # Default fallback to non-streaming generate
        res = await self.generate(system_instruction, messages, timeout)
        if res.ok:
            yield {"type": "chunk", "text": res.text}
            yield {"type": "done", "provider": res.provider, "model": res.model}
        else:
            yield {"type": "error", "error": res.error, "retryable": res.retryable}


class GeminiProvider(BaseAIProvider):
    name = "gemini"
    FALLBACK_MODEL = "gemini-3.5-flash-lite"
    RETIRED_MODELS = {
        "gemini-1.5-flash",
        "gemini-1.5-pro",
        "gemini-2.0-flash",
        "gemini-2.0-flash-exp",
        "gemini-2.5-flash",
    }

    @property
    def clean_model(self) -> str:
        m = settings.GEMINI_MODEL.strip()
        m = m[7:] if m.startswith("models/") else m
        if m in self.RETIRED_MODELS or not m:
            return self.FALLBACK_MODEL
        return m

    def is_configured(self) -> bool:
        return bool(settings.GEMINI_API_KEY.strip())

    async def check_health(self, force: bool = False) -> Dict[str, Any]:
        model = self.clean_model
        if not self.is_configured():
            return {
                "name": self.name,
                "configured": False,
                "available": False,
                "status": "unconfigured",
                "model": model,
                "error": "GEMINI_API_KEY is not configured.",
            }
        cached = _health_cache.get(self.name)
        if not force and cached and (time.time() - cached["checked_at"]) < HEALTH_CACHE_TTL_SECONDS:
            return {"name": self.name, **{k: v for k, v in cached.items() if k != "checked_at"}}

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
        try:
            client = get_async_client()
            resp = await client.get(
                url,
                headers={"x-goog-api-key": settings.GEMINI_API_KEY.strip()},
                timeout=6.0,
            )
            if resp.status_code == 200:
                methods = resp.json().get("supportedGenerationMethods", [])
                if "generateContent" in methods:
                    record_provider_runtime_status(self.name, True, model)
                else:
                    record_provider_runtime_status(
                        self.name, False, model, f"Model '{model}' does not support generateContent."
                    )
            else:
                record_provider_runtime_status(
                    self.name, False, model, _extract_error_detail(resp, "Gemini")
                )
        except Exception as exc:
            record_provider_runtime_status(
                self.name, False, model, f"Gemini connectivity error: {type(exc).__name__}"
            )
        return {"name": self.name, **{k: v for k, v in _health_cache[self.name].items() if k != "checked_at"}}

    def _build_payload(self, system_instruction: str, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        contents: List[Dict[str, Any]] = []
        for m in messages:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})
        return {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": contents,
        }

    async def generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> ProviderResult:
        model = self.clean_model
        if not self.is_configured():
            return ProviderResult(
                ok=False, provider=self.name, model=model, error="GEMINI_API_KEY is not configured."
            )

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": settings.GEMINI_API_KEY.strip()}
        payload = self._build_payload(system_instruction, messages)
        client = get_async_client()

        last_err = "Gemini request failed."
        for attempt in range(3):
            try:
                resp = await client.post(url, headers=headers, json=payload, timeout=timeout)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in parts).strip()
                        if text:
                            record_provider_runtime_status(self.name, True, model)
                            return ProviderResult(ok=True, provider=self.name, model=model, text=text)
                    last_err = "Gemini returned an empty response."
                    break
                last_err = _extract_error_detail(resp, "Gemini")
                if not _is_retryable_status(resp.status_code):
                    record_provider_runtime_status(self.name, False, model, last_err)
                    return ProviderResult(ok=False, provider=self.name, model=model, error=last_err, retryable=False)
            except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.RemoteProtocolError, httpx.ConnectError) as exc:
                last_err = f"Gemini transient error ({type(exc).__name__})"
                logger.warning("Gemini attempt %d failed: %s", attempt + 1, type(exc).__name__)
            except Exception as exc:
                last_err = f"Gemini error ({type(exc).__name__})"
                logger.warning("Gemini unexpected error: %s", type(exc).__name__)
                break

            if attempt < 2:
                await asyncio.sleep(_backoff_delay(attempt))

        record_provider_runtime_status(self.name, False, model, last_err)
        return ProviderResult(ok=False, provider=self.name, model=model, error=last_err, retryable=True)

    async def stream_generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        model = self.clean_model
        if not self.is_configured():
            yield {"type": "error", "error": "GEMINI_API_KEY is not configured.", "retryable": False}
            return

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"
        headers = {"x-goog-api-key": settings.GEMINI_API_KEY.strip()}
        payload = self._build_payload(system_instruction, messages)
        client = get_async_client()

        last_err = "Gemini stream failed."
        for attempt in range(3):
            emitted_any = False
            try:
                async with client.stream("POST", url, headers=headers, json=payload, timeout=timeout) as resp:
                    if resp.status_code != 200:
                        await resp.aread()
                        last_err = _extract_error_detail(resp, "Gemini")
                        if not _is_retryable_status(resp.status_code):
                            record_provider_runtime_status(self.name, False, model, last_err)
                            yield {"type": "error", "error": last_err, "retryable": False}
                            return
                    else:
                        async for line in resp.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            raw_json = line[5:].strip()
                            if not raw_json or raw_json == "[DONE]":
                                continue
                            try:
                                chunk_data = json.loads(raw_json)
                                candidates = chunk_data.get("candidates", [])
                                if candidates:
                                    parts = candidates[0].get("content", {}).get("parts", [])
                                    text = "".join(p.get("text", "") for p in parts)
                                    if text:
                                        emitted_any = True
                                        yield {"type": "chunk", "text": text}
                            except json.JSONDecodeError:
                                continue
                        if emitted_any:
                            record_provider_runtime_status(self.name, True, model)
                            yield {"type": "done", "provider": self.name, "model": model}
                            return
                        last_err = "Gemini returned an empty stream."
            except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.RemoteProtocolError, httpx.ConnectError) as exc:
                last_err = f"Gemini transient error ({type(exc).__name__})"
                logger.warning("Gemini stream attempt %d failed: %s", attempt + 1, type(exc).__name__)
                if emitted_any:
                    # Partial response already streamed; stop cleanly rather than duplicating text
                    yield {"type": "done", "provider": self.name, "model": model}
                    return
            except Exception as exc:
                last_err = f"Gemini error ({type(exc).__name__})"
                break

            if attempt < 2:
                await asyncio.sleep(_backoff_delay(attempt))

        record_provider_runtime_status(self.name, False, model, last_err)
        yield {"type": "error", "error": last_err, "retryable": True}


class OpenAICompatibleProvider(BaseAIProvider):
    def __init__(self, name: str, api_url: str, models_url: str, api_key: str, model: str):
        self.name = name
        self.api_url = api_url
        self.models_url = models_url
        self.api_key = api_key
        self.model = model

    def is_configured(self) -> bool:
        return bool(self.api_key.strip())

    async def check_health(self, force: bool = False) -> Dict[str, Any]:
        if not self.is_configured():
            return {
                "name": self.name,
                "configured": False,
                "available": False,
                "status": "unconfigured",
                "model": self.model,
                "error": f"{self.name.upper()}_API_KEY is not configured.",
            }
        cached = _health_cache.get(self.name)
        if not force and cached and (time.time() - cached["checked_at"]) < HEALTH_CACHE_TTL_SECONDS:
            return {"name": self.name, **{k: v for k, v in cached.items() if k != "checked_at"}}

        try:
            client = get_async_client()
            resp = await client.get(
                self.models_url,
                headers={"Authorization": f"Bearer {self.api_key.strip()}"},
                timeout=6.0,
            )
            if resp.status_code == 200:
                record_provider_runtime_status(self.name, True, self.model)
            else:
                record_provider_runtime_status(
                    self.name, False, self.model, _extract_error_detail(resp, self.name.capitalize())
                )
        except Exception as exc:
            record_provider_runtime_status(
                self.name, False, self.model, f"{self.name} connectivity error: {type(exc).__name__}"
            )
        return {"name": self.name, **{k: v for k, v in _health_cache[self.name].items() if k != "checked_at"}}

    async def generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> ProviderResult:
        if not self.is_configured():
            return ProviderResult(
                ok=False, provider=self.name, model=self.model, error=f"{self.name.upper()}_API_KEY is not configured."
            )

        chat_messages = [{"role": "system", "content": system_instruction}] + [
            {"role": m["role"], "content": m["content"]} for m in messages
        ]
        client = get_async_client()
        last_err = f"{self.name} request failed."

        for attempt in range(3):
            try:
                resp = await client.post(
                    self.api_url,
                    headers={"Authorization": f"Bearer {self.api_key.strip()}"},
                    json={"model": self.model, "messages": chat_messages, "temperature": 0.4},
                    timeout=timeout,
                )
                if resp.status_code == 200:
                    choices = resp.json().get("choices", [])
                    if choices:
                        text = (choices[0].get("message", {}).get("content") or "").strip()
                        if text:
                            record_provider_runtime_status(self.name, True, self.model)
                            return ProviderResult(ok=True, provider=self.name, model=self.model, text=text)
                    last_err = f"{self.name} returned an empty response."
                    break
                last_err = _extract_error_detail(resp, self.name.capitalize())
                if not _is_retryable_status(resp.status_code):
                    record_provider_runtime_status(self.name, False, self.model, last_err)
                    return ProviderResult(ok=False, provider=self.name, model=self.model, error=last_err, retryable=False)
            except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.RemoteProtocolError, httpx.ConnectError) as exc:
                last_err = f"{self.name} transient error ({type(exc).__name__})"
            except Exception as exc:
                last_err = f"{self.name} error ({type(exc).__name__})"
                break

            if attempt < 2:
                await asyncio.sleep(_backoff_delay(attempt))

        record_provider_runtime_status(self.name, False, self.model, last_err)
        return ProviderResult(ok=False, provider=self.name, model=self.model, error=last_err, retryable=True)

    async def stream_generate(
        self,
        system_instruction: str,
        messages: List[Dict[str, str]],
        timeout: float,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        if not self.is_configured():
            yield {"type": "error", "error": f"{self.name.upper()}_API_KEY is not configured.", "retryable": False}
            return

        chat_messages = [{"role": "system", "content": system_instruction}] + [
            {"role": m["role"], "content": m["content"]} for m in messages
        ]
        client = get_async_client()
        last_err = f"{self.name} stream failed."

        for attempt in range(3):
            emitted_any = False
            try:
                async with client.stream(
                    "POST",
                    self.api_url,
                    headers={"Authorization": f"Bearer {self.api_key.strip()}"},
                    json={"model": self.model, "messages": chat_messages, "temperature": 0.4, "stream": True},
                    timeout=timeout,
                ) as resp:
                    if resp.status_code != 200:
                        await resp.aread()
                        last_err = _extract_error_detail(resp, self.name.capitalize())
                        if not _is_retryable_status(resp.status_code):
                            record_provider_runtime_status(self.name, False, self.model, last_err)
                            yield {"type": "error", "error": last_err, "retryable": False}
                            return
                    else:
                        async for line in resp.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            raw_json = line[5:].strip()
                            if not raw_json or raw_json == "[DONE]":
                                continue
                            try:
                                chunk = json.loads(raw_json)
                                delta = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                if delta:
                                    emitted_any = True
                                    yield {"type": "chunk", "text": delta}
                            except json.JSONDecodeError:
                                continue
                        if emitted_any:
                            record_provider_runtime_status(self.name, True, self.model)
                            yield {"type": "done", "provider": self.name, "model": self.model}
                            return
                        last_err = f"{self.name} returned an empty stream."
            except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.RemoteProtocolError, httpx.ConnectError) as exc:
                last_err = f"{self.name} transient error ({type(exc).__name__})"
                if emitted_any:
                    yield {"type": "done", "provider": self.name, "model": self.model}
                    return
            except Exception as exc:
                last_err = f"{self.name} error ({type(exc).__name__})"
                break

            if attempt < 2:
                await asyncio.sleep(_backoff_delay(attempt))

        record_provider_runtime_status(self.name, False, self.model, last_err)
        yield {"type": "error", "error": last_err, "retryable": True}


def get_provider_chain() -> List[BaseAIProvider]:
    registry: Dict[str, BaseAIProvider] = {
        "gemini": GeminiProvider(),
        "groq": OpenAICompatibleProvider(
            name="groq",
            api_url="https://api.groq.com/openai/v1/chat/completions",
            models_url="https://api.groq.com/openai/v1/models",
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL,
        ),
        "openai": OpenAICompatibleProvider(
            name="openai",
            api_url="https://api.openai.com/v1/chat/completions",
            models_url="https://api.openai.com/v1/models",
            api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
        ),
    }

    order = [settings.AI_PRIMARY_PROVIDER.lower(), settings.AI_SECONDARY_PROVIDER.lower()]
    for name in ("gemini", "groq", "openai"):
        if name not in order:
            order.append(name)

    return [registry[name] for name in order if name in registry]
