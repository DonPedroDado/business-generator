"""Unit tests for CONFIG-01 through CONFIG-04 — config_loader.py.

Covers:
  - Provider-matched env var resolution (no last-write-wins bug)
  - validate_llm_config raises ConfigError (not returns str)
  - Ollama defaults api_key to 'ollama' without env var
  - timeout_seconds maps to litellm timeout param
  - _build_litellm_kwargs base_url for ollama
"""
import pytest

from business_generator.config_loader import (
    ConfigError,
    _build_litellm_kwargs,
    _build_model_string,
    load_llm_config,
    validate_llm_config,
)


# ---------------------------------------------------------------------------
# load_llm_config — env var resolution
# ---------------------------------------------------------------------------


def test_load_llm_config_openai_key(tmp_path, monkeypatch):
    """provider=openai + OPENAI_API_KEY set → api_key resolved from OPENAI_API_KEY."""
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text('{"provider": "openai", "model": "gpt-4o"}')

    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-test")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    config = load_llm_config(cfg_file)

    assert config["api_key"] == "sk-openai-test"


def test_load_llm_config_openai_not_overwritten_by_anthropic(tmp_path, monkeypatch):
    """provider=openai + both OPENAI_API_KEY and ANTHROPIC_API_KEY set → api_key from OPENAI_API_KEY."""
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text('{"provider": "openai", "model": "gpt-4o"}')

    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-correct")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-wrong")
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    config = load_llm_config(cfg_file)

    assert config["api_key"] == "sk-openai-correct"


def test_load_llm_config_anthropic_key(tmp_path, monkeypatch):
    """provider=anthropic + ANTHROPIC_API_KEY set → api_key from ANTHROPIC_API_KEY."""
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text('{"provider": "anthropic", "model": "claude-3-5-sonnet-20241022"}')

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    config = load_llm_config(cfg_file)

    assert config["api_key"] == "sk-ant-test"


def test_load_llm_config_mistral_key(tmp_path, monkeypatch):
    """provider=mistral + MISTRAL_API_KEY set → api_key from MISTRAL_API_KEY."""
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text('{"provider": "mistral", "model": "mistral-small"}')

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("MISTRAL_API_KEY", "sk-mistral-test")

    config = load_llm_config(cfg_file)

    assert config["api_key"] == "sk-mistral-test"


def test_load_llm_config_ollama_no_env_var(tmp_path, monkeypatch):
    """provider=ollama, no env var → api_key absent from load (validate_llm_config sets it)."""
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text('{"provider": "ollama", "model": "llama3.2"}')

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    config = load_llm_config(cfg_file)

    assert "api_key" not in config


def test_load_llm_config_env_var_overrides(tmp_path, monkeypatch):
    """LLM_PROVIDER and LLM_MODEL env vars override config file values."""
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text('{"provider": "openai", "model": "gpt-3.5-turbo"}')

    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("LLM_MODEL", "claude-3-haiku-20240307")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    config = load_llm_config(cfg_file)

    assert config["provider"] == "anthropic"
    assert config["model"] == "claude-3-haiku-20240307"


# ---------------------------------------------------------------------------
# validate_llm_config — raises ConfigError
# ---------------------------------------------------------------------------


def test_validate_missing_provider_raises():
    """validate_llm_config() missing provider → raises ConfigError containing 'provider'."""
    config = {"model": "gpt-4o", "api_key": "sk-test"}

    with pytest.raises(ConfigError) as exc_info:
        validate_llm_config(config)

    assert "provider" in str(exc_info.value)


def test_validate_missing_model_raises():
    """validate_llm_config() missing model → raises ConfigError containing 'model'."""
    config = {"provider": "openai", "api_key": "sk-test"}

    with pytest.raises(ConfigError) as exc_info:
        validate_llm_config(config)

    assert "model" in str(exc_info.value)


def test_validate_missing_api_key_raises():
    """validate_llm_config() missing api_key for non-ollama → raises ConfigError containing 'api_key'."""
    config = {"provider": "openai", "model": "gpt-4o"}

    with pytest.raises(ConfigError) as exc_info:
        validate_llm_config(config)

    assert "api_key" in str(exc_info.value)


def test_validate_ollama_no_api_key_sets_default():
    """validate_llm_config() provider=ollama, no api_key → sets api_key='ollama', no exception."""
    config = {"provider": "ollama", "model": "llama3.2"}

    validate_llm_config(config)  # must not raise

    assert config["api_key"] == "ollama"


# ---------------------------------------------------------------------------
# _build_model_string
# ---------------------------------------------------------------------------


def test_build_model_string_openai():
    """_build_model_string('openai', 'gpt-4o') → 'gpt-4o' (no prefix)."""
    assert _build_model_string("openai", "gpt-4o") == "gpt-4o"


def test_build_model_string_anthropic():
    """_build_model_string('anthropic', 'claude-3-5-sonnet-20241022') → 'anthropic/claude-3-5-sonnet-20241022'."""
    assert (
        _build_model_string("anthropic", "claude-3-5-sonnet-20241022")
        == "anthropic/claude-3-5-sonnet-20241022"
    )


def test_build_model_string_ollama():
    """_build_model_string('ollama', 'llama3.2') → 'ollama/llama3.2'."""
    assert _build_model_string("ollama", "llama3.2") == "ollama/llama3.2"


# ---------------------------------------------------------------------------
# _build_litellm_kwargs
# ---------------------------------------------------------------------------


def test_build_litellm_kwargs_timeout_mapping():
    """timeout_seconds in config → kwargs['timeout'] (not kwargs['timeout_seconds'])."""
    config = {
        "provider": "openai",
        "model": "gpt-4o",
        "api_key": "sk-test",
        "timeout_seconds": 30,
    }
    messages = [{"role": "user", "content": "hello"}]

    kwargs = _build_litellm_kwargs(config, messages)

    assert kwargs["timeout"] == 30
    assert "timeout_seconds" not in kwargs


def test_build_litellm_kwargs_ollama_base_url():
    """_build_litellm_kwargs with provider=ollama → kwargs['base_url'] = 'http://localhost:11434'."""
    config = {
        "provider": "ollama",
        "model": "llama3.2",
        "api_key": "ollama",
    }
    messages = [{"role": "user", "content": "hello"}]

    kwargs = _build_litellm_kwargs(config, messages)

    assert kwargs["base_url"] == "http://localhost:11434"
