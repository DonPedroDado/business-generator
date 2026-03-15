"""Shared LLM configuration loader for all phases.

Provides:
  - ConfigError: raised when config keys are missing or invalid
  - load_llm_config: reads config file + applies env var overrides (provider-matched)
  - validate_llm_config: raises ConfigError if required keys are absent
  - _build_model_string: builds the LiteLLM model string for a given provider
  - _build_litellm_kwargs: builds kwargs dict for litellm.completion()

CONFIG-01 through CONFIG-04: provider-matched env var resolution — no last-write-wins.
"""
import json
import os
from pathlib import Path

# Maps each supported provider to its corresponding API key env var.
# Ollama is intentionally absent — it defaults to the string 'ollama' in validate_llm_config.
_PROVIDER_ENV_KEY_MAP: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "mistral": "MISTRAL_API_KEY",
}


class ConfigError(Exception):
    """Raised when the LLM configuration is missing required keys or is invalid."""


def load_llm_config(config_path: Path) -> dict:
    """Load LLM config from file and apply env var overrides.

    Reads the JSON file at config_path if it exists, then applies:
      1. LLM_PROVIDER and LLM_MODEL env vars (always override file values).
      2. Provider-matched API key env var only — resolves api_key from the env
         var that corresponds to the configured provider, not from all three.

    Returns a dict that may be incomplete — call validate_llm_config() to check.

    Args:
        config_path: Path to the JSON config file (e.g. data/config.json).

    Returns:
        Config dict with file values + env var overrides applied.
    """
    config: dict = {}
    if config_path.exists():
        config = json.loads(config_path.read_text())

    # Step 1: Apply LLM_PROVIDER / LLM_MODEL overrides (provider/model only)
    for env_key, cfg_key in (("LLM_PROVIDER", "provider"), ("LLM_MODEL", "model")):
        if env_key in os.environ:
            config[cfg_key] = os.environ[env_key]

    # Step 2: Resolve api_key from provider-matched env var only
    # Use the provider from the config (after potential override above).
    provider = config.get("provider", "")
    api_key_env = _PROVIDER_ENV_KEY_MAP.get(provider)
    if api_key_env and api_key_env in os.environ:
        config["api_key"] = os.environ[api_key_env]

    return config


def validate_llm_config(config: dict) -> None:
    """Validate that the config contains all required keys.

    For provider='ollama', sets api_key='ollama' if missing (LiteLLM requires
    a non-None api_key even for local providers).

    Raises:
        ConfigError: if any of {provider, model, api_key} are absent after the
            ollama default is applied.
    """
    if config.get("provider") == "ollama" and not config.get("api_key"):
        config["api_key"] = "ollama"

    required = {"provider", "model", "api_key"}
    missing = required - set(config.keys())
    if missing:
        raise ConfigError(
            f"LLM config missing required keys: {', '.join(sorted(missing))}.\n"
            "Set in data/config.json or via environment variables.\n"
            '{"provider": "openai", "model": "gpt-4o", "api_key": "sk-..."}'
        )


def _build_model_string(provider: str, model: str) -> str:
    """Build the LiteLLM model string for a given provider and model.

    OpenAI uses the model name as-is (e.g. 'gpt-4o').
    All other providers use 'provider/model' format
    (e.g. 'anthropic/claude-3-5-sonnet-20241022', 'ollama/llama3.2').

    Args:
        provider: Provider name (e.g. 'openai', 'anthropic', 'ollama').
        model: Model name (e.g. 'gpt-4o', 'llama3.2').

    Returns:
        LiteLLM-formatted model string.
    """
    if provider == "openai":
        return model
    return f"{provider}/{model}"


def _build_litellm_kwargs(config: dict, messages: list) -> dict:
    """Build the kwargs dict for litellm.completion() from a validated config.

    Maps config keys to litellm parameter names:
      - timeout_seconds → timeout (litellm does not accept timeout_seconds)
      - provider=ollama → base_url defaults to 'http://localhost:11434'
      - temperature, max_tokens included only if present in config

    Args:
        config: Validated config dict (must pass validate_llm_config first).
        messages: List of message dicts for the completion call.

    Returns:
        kwargs dict ready for litellm.completion(**kwargs).
    """
    kwargs: dict = {
        "model": _build_model_string(config["provider"], config["model"]),
        "messages": messages,
        "api_key": config["api_key"],
    }

    # Map timeout_seconds → timeout (litellm param name)
    if "timeout_seconds" in config:
        kwargs["timeout"] = config["timeout_seconds"]

    # Ollama and explicit base_url configs
    if config["provider"] == "ollama":
        kwargs["base_url"] = config.get("base_url", "http://localhost:11434")
    elif "base_url" in config:
        kwargs["base_url"] = config["base_url"]

    # Optional params — only include if present
    if "temperature" in config:
        kwargs["temperature"] = config["temperature"]
    if "max_tokens" in config:
        kwargs["max_tokens"] = config["max_tokens"]

    return kwargs
