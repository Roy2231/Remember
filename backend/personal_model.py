"""Lets each account use its own language model key.

On a shared server the model key in the environment belongs to whoever runs
it. An account can instead save a key of its own, which is then used for that
account's requests only. Keys are encrypted with ``SECRET_KEY`` before they
are written to the database and are never sent back to the browser.

Only the services listed in ``PROVIDERS`` can be chosen. A free-form address
would let anyone make this server send requests to machines on its own
network.
"""
import base64
import hashlib
import logging
import os

from cryptography.fernet import Fernet, InvalidToken

import llm
from llm.http_providers import AnthropicProvider, PersonalProvider

logger = logging.getLogger(__name__)

PROVIDERS = {
    "openrouter": {"label": "OpenRouter", "base_url": "https://openrouter.ai/api/v1",
                   "example_model": "google/gemma-4-26b-a4b-it:free", "keys_url": "https://openrouter.ai/keys"},
    "openai": {"label": "OpenAI", "base_url": "https://api.openai.com/v1",
               "example_model": "gpt-4o-mini", "keys_url": "https://platform.openai.com/api-keys"},
    "anthropic": {"label": "Anthropic", "base_url": None,
                  "example_model": "claude-haiku-5-5", "keys_url": "https://console.anthropic.com/settings/keys"},
    "groq": {"label": "Groq", "base_url": "https://api.groq.com/openai/v1",
             "example_model": "openai/gpt-oss-20b", "keys_url": "https://console.groq.com/keys"},
    "gemini": {"label": "Google AI Studio", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
               "example_model": "gemini-3-flash-preview", "keys_url": "https://aistudio.google.com/apikey"},
}
SETTING_ID = "model"

# Tests swap in an httpx.MockTransport here.
transport = None


def can_store():
    """Keys can only be saved when the server has a secret to encrypt them with."""
    return bool(os.environ.get("SECRET_KEY"))


def _fernet():
    digest = hashlib.sha256(os.environ["SECRET_KEY"].encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _preview(key):
    return key[:6] + "..." + key[-4:] if len(key) > 12 else "..."


def provider_for(provider_id, api_key):
    if provider_id == "anthropic":
        return AnthropicProvider(api_key=api_key, transport=transport)
    return PersonalProvider(PROVIDERS[provider_id]["base_url"], api_key, transport=transport)


def to_document(provider_id, model, api_key, now):
    return {
        "id": SETTING_ID, "provider": provider_id, "model": model,
        "key_encrypted": _fernet().encrypt(api_key.encode()).decode(),
        "key_preview": _preview(api_key), "updated_at": now,
    }


def describe(doc):
    """What the browser may see of a saved key."""
    if not doc or doc.get("provider") not in PROVIDERS:
        return None
    return {"provider": doc["provider"], "provider_label": PROVIDERS[doc["provider"]]["label"],
            "model": doc["model"], "key_preview": doc.get("key_preview", "..."), "updated_at": doc.get("updated_at")}


def activate(doc):
    """Use the saved key for the rest of this request. Returns True when one is in use."""
    llm.use_personal(None)
    if not doc or not can_store() or doc.get("provider") not in PROVIDERS:
        return False
    try:
        api_key = _fernet().decrypt(doc["key_encrypted"].encode()).decode()
    except (InvalidToken, KeyError, ValueError):
        # SECRET_KEY changed since the key was saved. The person has to enter it again.
        logger.warning("A saved model key could not be decrypted and is being ignored")
        return False
    label = f"{doc['model']} (your {PROVIDERS[doc['provider']]['label']} key)"
    llm.use_personal(provider_for(doc["provider"], api_key), doc["model"], label)
    return True
