"""Built-in providers that talk plain HTTPS, so no vendor SDK is required."""
import os

import httpx

from .base import LLMError, LLMProvider

DEFAULT_TIMEOUT = 60.0


def _max_tokens():
    return int(os.environ.get("LLM_MAX_TOKENS", "1024"))


def _csv_env(name):
    return [v.strip() for v in os.environ.get(name, "").split(",") if v.strip()]


class _HttpProvider(LLMProvider):
    def __init__(self, transport=None):
        # ``transport`` lets tests swap in httpx.MockTransport.
        self._transport = transport

    async def _post(self, url, headers, body):
        timeout = float(os.environ.get("LLM_TIMEOUT_SECONDS", DEFAULT_TIMEOUT))
        try:
            async with httpx.AsyncClient(timeout=timeout, transport=self._transport) as client:
                res = await client.post(url, headers=headers, json=body)
        except httpx.HTTPError as e:
            raise LLMError(f"{self.name}: request failed: {e}") from e
        if res.status_code >= 400:
            raise LLMError(f"{self.name}: HTTP {res.status_code}: {res.text[:300]}")
        try:
            return res.json()
        except ValueError as e:
            raise LLMError(f"{self.name}: reply was not JSON") from e


class OpenAICompatibleProvider(_HttpProvider):
    """Any server that speaks the OpenAI ``/chat/completions`` format.

    That covers OpenAI itself and most others: Ollama, LM Studio, vLLM, Groq,
    OpenRouter, Together, Mistral, DeepSeek and so on.
    """

    def __init__(self, name, *, key_env=None, base_url_env=None, default_base_url=None,
                 models_env=None, transport=None):
        super().__init__(transport)
        self.name = name
        self._key_env = key_env
        self._base_url_env = base_url_env
        self._default_base_url = default_base_url
        self._models_env = models_env

    def _key(self):
        return os.environ.get(self._key_env, "") if self._key_env else ""

    def _base_url(self):
        url = os.environ.get(self._base_url_env, "") if self._base_url_env else ""
        return (url or self._default_base_url or "").rstrip("/")

    def is_configured(self):
        if not self._base_url():
            return False
        # A hosted API needs its key; a self-hosted one is on once it is pointed at.
        if self._default_base_url and self._key_env:
            return bool(self._key())
        return bool(os.environ.get(self._base_url_env or "", "") or self.models())

    def models(self):
        return [{"model": m, "label": f"{m} ({self.name})"} for m in _csv_env(self._models_env or "")]

    async def complete(self, *, model, system, prompt, purpose="chat"):
        headers = {"Content-Type": "application/json"}
        if self._key():
            headers["Authorization"] = f"Bearer {self._key()}"
        data = await self._post(f"{self._base_url()}/chat/completions", headers, {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        })
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"{self.name}: unexpected reply shape") from e
        if not text:
            raise LLMError(f"{self.name}: empty reply")
        return text


class PersonalProvider(OpenAICompatibleProvider):
    """An OpenAI-compatible service reached with one account's own key (see personal_model.py)."""

    def __init__(self, base_url, api_key, transport=None):
        super().__init__("own", transport=transport)
        self._fixed_base_url = base_url.rstrip("/")
        self._fixed_key = api_key

    def _key(self):
        return self._fixed_key

    def _base_url(self):
        return self._fixed_base_url

    def is_configured(self):
        return True


class AnthropicProvider(_HttpProvider):
    name = "anthropic"

    def __init__(self, api_key=None, transport=None):
        """With ``api_key`` it uses that key (an account's own); otherwise ANTHROPIC_API_KEY."""
        super().__init__(transport)
        self._fixed_key = api_key

    def _key(self):
        return self._fixed_key or os.environ.get("ANTHROPIC_API_KEY", "")

    def is_configured(self):
        return bool(self._key())

    async def complete(self, *, model, system, prompt, purpose="chat"):
        # An account's own key always goes to Anthropic itself, never to a redirected address.
        base = "https://api.anthropic.com" if self._fixed_key else os.environ.get(
            "ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
        data = await self._post(f"{base}/v1/messages", {
            "x-api-key": self._key(),
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }, {
            "model": model,
            "max_tokens": _max_tokens(),
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        })
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        if not text:
            raise LLMError(f"anthropic: no text in reply (stop_reason={data.get('stop_reason')})")
        return text


class GeminiProvider(_HttpProvider):
    name = "gemini"

    def _key(self):
        return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""

    def is_configured(self):
        return bool(self._key())

    async def complete(self, *, model, system, prompt, purpose="chat"):
        base = os.environ.get("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com").rstrip("/")
        data = await self._post(f"{base}/v1beta/models/{model}:generateContent", {
            "x-goog-api-key": self._key(),
            "Content-Type": "application/json",
        }, {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        })
        try:
            parts = data["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("gemini: unexpected reply shape") from e
        text = "".join(p.get("text", "") for p in parts)
        if not text:
            raise LLMError("gemini: empty reply")
        return text
