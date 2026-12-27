"""LLM provider abstraction.

Providers are selected with LLM_PROVIDER (gemini | openai | local).
API keys come only from environment variables, never from source code.
Unconfigured providers raise LLMNotConfigured instead of faking a reply.
"""
import json
import urllib.error
import urllib.request

from .config import Settings


class LLMNotConfigured(Exception):
    pass


class LLMError(Exception):
    pass


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings):
        self.settings = settings

    def complete(self, prompt: str) -> str:
        if not self.settings.llm_api_key:
            raise LLMNotConfigured(
                "LLM not configured: set LLM_API_KEY in backend/.env (Gemini free tier key)."
            )
        model = self.settings.llm_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "x-goog-api-key": self.settings.llm_api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="ignore")[:300]
            raise LLMError(f"Gemini returned HTTP {e.code}: {detail}") from e
        except Exception as e:  # network etc.
            raise LLMError(f"Gemini request failed: {e}") from e
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("Gemini response had no text content.") from e


class OpenAICompatibleProvider:
    """Works for OpenAI and local servers exposing /v1/chat/completions
    (e.g. Ollama / LM Studio) via LLM_BASE_URL."""

    def __init__(self, settings: Settings, name: str):
        self.settings = settings
        self.name = name

    def complete(self, prompt: str) -> str:
        base = self.settings.llm_base_url.rstrip("/")
        if self.name == "openai" and not base:
            base = "https://api.openai.com/v1"
        if not base:
            raise LLMNotConfigured(
                "LLM not configured: set LLM_BASE_URL in backend/.env for the local provider."
            )
        if self.name == "openai" and not self.settings.llm_api_key:
            raise LLMNotConfigured("LLM not configured: set LLM_API_KEY in backend/.env.")
        body = json.dumps(
            {"model": self.settings.llm_model, "messages": [{"role": "user", "content": prompt}]}
        ).encode()
        headers = {"Content-Type": "application/json"}
        if self.settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.llm_api_key}"
        req = urllib.request.Request(f"{base}/chat/completions", data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="ignore")[:300]
            raise LLMError(f"{self.name} provider returned HTTP {e.code}: {detail}") from e
        except Exception as e:
            raise LLMError(f"{self.name} provider request failed: {e}") from e
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"{self.name} response had no text content.") from e


def get_provider(settings: Settings):
    provider = settings.llm_provider
    if provider == "gemini":
        return GeminiProvider(settings)
    if provider in ("openai", "local"):
        return OpenAICompatibleProvider(settings, provider)
    raise LLMNotConfigured(
        f"Unknown LLM_PROVIDER '{provider}'. Use gemini, openai, or local."
    )


def provider_status(settings: Settings) -> dict:
    configured = bool(settings.llm_api_key) or (
        settings.llm_provider == "local" and bool(settings.llm_base_url)
    )
    return {
        "provider": settings.llm_provider,
        "model": settings.llm_model,
        "configured": configured,
    }
