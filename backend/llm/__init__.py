"""Pluggable LLM layer.

Everything in the app that needs a model calls ``llm.complete(...)``. Which
service answers is decided by configuration, not code:

* set ``OPENAI_API_KEY`` / ``ANTHROPIC_API_KEY`` / ``GEMINI_API_KEY`` for the hosted APIs
* set ``OLLAMA_MODELS`` (and optionally ``OLLAMA_BASE_URL``) for local Ollama models
* set ``LLM_BASE_URL`` + ``LLM_MODELS`` (+ ``LLM_API_KEY``) for any other
  OpenAI-compatible server
* or register your own provider from a plugin (see docs/extending.md)

A model id is either a catalog name such as ``"gpt-4o-mini"`` or the explicit
form ``"<provider>:<model>"`` such as ``"ollama:llama3.2"``.

On a shared server an account can bring its own key (personal_model.py). While
one is in use for a request, it is the only model that request can call.
"""
import os
from contextvars import ContextVar

from .base import LLMError, LLMProvider
from .http_providers import AnthropicProvider, GeminiProvider, OpenAICompatibleProvider

__all__ = [
    "LLMError", "LLMProvider", "register_provider", "get_provider", "providers",
    "available_models", "is_known_model", "default_model", "default_extractor_model",
    "resolve", "complete", "use_personal", "personal", "server_models",
]

# Well-known models, offered when their vendor is reachable.
CATALOG = {
    "gpt-4o-mini": {"provider": "openai", "model": "gpt-4o-mini", "label": "GPT-4o Mini"},
    "gpt-4o": {"provider": "openai", "model": "gpt-4o", "label": "GPT-4o"},
    "gpt-5.2": {"provider": "openai", "model": "gpt-5.2", "label": "GPT-5.2"},
    "claude-sonnet-4.5": {"provider": "anthropic", "model": "claude-sonnet-4-5-20250929", "label": "Claude Sonnet 4.5"},
    "claude-sonnet-4": {"provider": "anthropic", "model": "claude-sonnet-4-20250514", "label": "Claude Sonnet 4"},
    "gemini-3-flash": {"provider": "gemini", "model": "gemini-3-flash-preview", "label": "Gemini 3 Flash"},
}

PREFERRED_DEFAULT = "gpt-4o-mini"
PREFERRED_EXTRACTOR = "claude-sonnet-4.5"

_providers = {}

# (provider, model, label) for the account's own key, or None to use the server's providers.
_personal = ContextVar("remember_personal_model", default=None)
PERSONAL_PREFIX = "own:"


def use_personal(provider, model=None, label=None):
    """Answer this request's calls with ``provider`` and ``model``. Pass None to stop."""
    _personal.set((provider, model, label or model) if provider else None)


def personal():
    return _personal.get()


def register_provider(provider):
    """Add (or replace) a provider. Plugins call this at import time."""
    if not provider.name:
        raise ValueError("LLM provider needs a name")
    _providers[provider.name] = provider
    return provider


def get_provider(name):
    return _providers.get(name)


def providers():
    return dict(_providers)


def _usable(name):
    p = _providers.get(name)
    return bool(p and p.is_configured())


def available_models():
    """{model_id: {"provider", "model", "label"}} for everything that can be called right now."""
    own = _personal.get()
    if own:
        return {PERSONAL_PREFIX + own[1]: {"provider": "own", "model": own[1], "label": own[2]}}
    return server_models()


def server_models():
    """The models reachable with the server's own configuration, whoever is asking."""
    models = {}
    for key, cfg in CATALOG.items():
        if _usable(cfg["provider"]):
            models[key] = {k: cfg[k] for k in ("provider", "model", "label")}
    for name, provider in _providers.items():
        if not provider.is_configured():
            continue
        for m in provider.models():
            models[f"{name}:{m['model']}"] = {
                "provider": name, "model": m["model"], "label": m.get("label", m["model"]),
            }
    # REMEMBER_MODELS adds arbitrary "<provider>:<model>" entries.
    for entry in os.environ.get("REMEMBER_MODELS", "").split(","):
        entry = entry.strip()
        name, _, model = entry.partition(":")
        if model and _usable(name):
            models.setdefault(entry, {"provider": name, "model": model, "label": f"{model} ({name})"})
    return models


def is_known_model(model_id):
    if not model_id:
        return False
    if model_id in available_models():
        return True
    if _personal.get():
        return False
    name, _, model = model_id.partition(":")
    return bool(model) and _usable(name)


def default_model():
    """The model used when none is asked for: REMEMBER_DEFAULT_MODEL, else the first available."""
    if _personal.get():
        return PERSONAL_PREFIX + _personal.get()[1]
    configured = os.environ.get("REMEMBER_DEFAULT_MODEL", "")
    if is_known_model(configured):
        return configured
    models = available_models()
    if PREFERRED_DEFAULT in models:
        return PREFERRED_DEFAULT
    return next(iter(models), PREFERRED_DEFAULT)


def default_extractor_model():
    if _personal.get():
        return default_model()
    configured = os.environ.get("REMEMBER_EXTRACTOR_MODEL", "")
    if is_known_model(configured):
        return configured
    if os.environ.get("REMEMBER_DEFAULT_MODEL") and is_known_model(os.environ["REMEMBER_DEFAULT_MODEL"]):
        return os.environ["REMEMBER_DEFAULT_MODEL"]
    return PREFERRED_EXTRACTOR if PREFERRED_EXTRACTOR in available_models() else default_model()


def resolve(model_id=None):
    """Turn a model id into ``(provider, model_name)``. Unknown ids fall back to the default."""
    own = _personal.get()
    if own:
        return own[0], own[1]
    for candidate in (model_id, default_model()):
        if not candidate:
            continue
        cfg = CATALOG.get(candidate)
        if cfg:
            if _usable(cfg["provider"]):
                return _providers[cfg["provider"]], cfg["model"]
            continue
        name, _, model = candidate.partition(":")
        if model and _usable(name):
            return _providers[name], model
    raise LLMError(
        "No LLM provider is configured. Set OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, "
        "OLLAMA_MODELS or LLM_BASE_URL — see docs/extending.md."
    )


async def complete(*, system, prompt, model=None, purpose="chat"):
    """Ask the configured LLM. The single entry point the rest of the app uses."""
    provider, model_name = resolve(model)
    return await provider.complete(model=model_name, system=system, prompt=prompt, purpose=purpose)


register_provider(OpenAICompatibleProvider(
    "openai", key_env="OPENAI_API_KEY", base_url_env="OPENAI_BASE_URL",
    default_base_url="https://api.openai.com/v1"))
register_provider(AnthropicProvider())
register_provider(GeminiProvider())
register_provider(OpenAICompatibleProvider(
    "ollama", base_url_env="OLLAMA_BASE_URL", models_env="OLLAMA_MODELS",
    default_base_url="http://localhost:11434/v1"))
register_provider(OpenAICompatibleProvider(
    "custom", key_env="LLM_API_KEY", base_url_env="LLM_BASE_URL", models_env="LLM_MODELS"))
