"""Provider-agnostic LLM configuration for DB-Curator.

Supports OpenRouter (paper default), direct OpenAI, Google Gemini
(via its OpenAI-compatible endpoint), or any custom OpenAI-compatible server.
"""
from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv
from langchain_core.utils.utils import secret_from_env
from langchain_openai import ChatOpenAI
from pydantic import Field, SecretStr

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

# Manuscript default models (via OpenRouter)
DEFAULT_MODELS = {
    "researcher": "google/gemini-2.5-flash",
    "critique": "openai/gpt-5-mini",
    "refinement": "google/gemini-2.5-flash",
    "upper_stream": "google/gemini-2.5-flash",
    "query_generator": "google/gemini-2.5-flash",
}

ROLE_ENV_KEYS = {
    "researcher": ("RESEARCH_MODEL_NAME", "DB_CURATOR_RESEARCHER_MODEL"),
    "critique": ("CRITIQUE_MODEL_NAME", "EVALUATOR_MODEL_NAME", "DB_CURATOR_CRITIQUE_MODEL"),
    "refinement": ("REFINEMENT_MODEL_NAME", "DB_CURATOR_REFINEMENT_MODEL"),
    "upper_stream": ("UPPER_STREAM_MODEL_NAME", "DB_CURATOR_UPPER_STREAM_MODEL"),
    "query_generator": ("QUERY_GENERATOR_MODEL_NAME", "RESEARCH_MODEL_NAME"),
}


class ChatOpenRouter(ChatOpenAI):
    """ChatOpenAI subclass configured for OpenRouter with automatic env lookup."""

    openai_api_key: Optional[SecretStr] = Field(
        alias="api_key",
        default_factory=secret_from_env("OPENROUTER_API_KEY", default=None),
    )

    @property
    def lc_secrets(self) -> dict[str, str]:
        return {"openai_api_key": "OPENROUTER_API_KEY"}

    def __init__(self, openai_api_key: Optional[str] = None, **kwargs):
        openai_api_key = openai_api_key or os.environ.get("OPENROUTER_API_KEY")
        base_url = kwargs.pop(
            "base_url",
            os.environ.get("OPENROUTER_BASE_URL", OPENROUTER_BASE_URL).strip() or OPENROUTER_BASE_URL,
        )
        super().__init__(base_url=base_url, openai_api_key=openai_api_key, **kwargs)


def resolve_model_name(role: str, override: Optional[str] = None) -> str:
    """Resolve the model name for an agent role from explicit override or env vars."""
    if override and override.strip():
        return override.strip()
    for key in ROLE_ENV_KEYS.get(role, ()):
        value = os.environ.get(key, "").strip()
        if value:
            return value
    return DEFAULT_MODELS.get(role, "google/gemini-2.5-flash")


def detect_llm_provider() -> tuple[str, Optional[str], Optional[str]]:
    """Return (provider, api_key, base_url) based on environment configuration."""
    explicit = os.environ.get("LLM_PROVIDER", "").strip().lower()
    custom_base = (
        os.environ.get("LLM_BASE_URL", "").strip()
        or os.environ.get("OPENAI_BASE_URL", "").strip()
        or None
    )
    openrouter_key = os.environ.get("OPENROUTER_API_KEY", "").strip() or None
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip() or None
    gemini_key = (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GOOGLE_API_KEY", "").strip()
        or None
    )

    if explicit == "openrouter" or (not explicit and openrouter_key):
        base = os.environ.get("OPENROUTER_BASE_URL", OPENROUTER_BASE_URL).strip() or OPENROUTER_BASE_URL
        return "openrouter", openrouter_key, base
    if explicit == "openai" or (not explicit and openai_key):
        return "openai", openai_key, custom_base
    if explicit == "gemini" or (not explicit and gemini_key):
        return "gemini", gemini_key, custom_base or GEMINI_OPENAI_BASE_URL
    if custom_base:
        return "custom", openrouter_key or openai_key or gemini_key or "EMPTY", custom_base
    return "unconfigured", None, None


def _adapt_model_for_provider(model_name: str, provider: str, base_url: Optional[str]) -> str:
    if provider == "openai" and not base_url and "/" in model_name:
        vendor, bare = model_name.split("/", 1)
        if vendor == "openai":
            return bare
        if vendor == "google":
            return "gpt-4o-mini"
    if provider == "gemini" and "/" in model_name:
        vendor, bare = model_name.split("/", 1)
        if vendor == "google":
            return bare
        return "gemini-2.5-flash"
    return model_name


def build_chat_model(
    role: str = "researcher",
    model_name: Optional[str] = None,
    temperature: float = 0.0,
    **kwargs,
) -> ChatOpenAI:
    """Build a LangChain chat model for the given DB-Curator role.

    Uses OpenRouter when OPENROUTER_API_KEY is set (matching the manuscript defaults),
    or seamlessly falls back to OPENAI_API_KEY, GEMINI_API_KEY/GOOGLE_API_KEY,
    or a custom LLM_BASE_URL.
    """
    provider, api_key, base_url = detect_llm_provider()
    resolved_model = resolve_model_name(role, override=model_name)

    if provider == "unconfigured" or not api_key:
        raise RuntimeError(
            "No LLM API key found. Set OPENROUTER_API_KEY (recommended, matches manuscript "
            "defaults), OPENAI_API_KEY, or GEMINI_API_KEY in your environment or .env file. "
            "See .env.example for details."
        )

    effective_model = _adapt_model_for_provider(resolved_model, provider, base_url)
    if provider == "openrouter":
        return ChatOpenRouter(
            model_name=effective_model,
            temperature=temperature,
            openai_api_key=api_key,
            base_url=base_url,
            **kwargs,
        )

    init_kwargs = dict(model_name=effective_model, temperature=temperature, openai_api_key=api_key, **kwargs)
    if base_url:
        init_kwargs["base_url"] = base_url
    return ChatOpenAI(**init_kwargs)
