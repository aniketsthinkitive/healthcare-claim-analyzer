from unittest.mock import patch

import pytest

from claim_analyzer.exceptions import APIKeyMissingError
from claim_analyzer.integrations.llm.factory import PROVIDER_REGISTRY, get_llm_client


@pytest.mark.django_db
class TestGetLLMClient:
    def test_unknown_provider_raises(self):
        with pytest.raises(ValueError, match="Unknown LLM provider 'nonexistent'"):
            get_llm_client(provider="nonexistent")

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_missing_api_key_raises(self, mock_settings):
        mock_settings.LLM_PROVIDER = "anthropic"
        mock_settings.LLM_API_KEY = ""
        with pytest.raises(APIKeyMissingError, match="LLM_API_KEY is required"):
            get_llm_client()

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_anthropic_provider(self, mock_settings):
        mock_settings.LLM_PROVIDER = "anthropic"
        mock_settings.LLM_API_KEY = "test-key"
        mock_settings.LLM_MODEL = "claude-sonnet-4-20250514"
        client = get_llm_client()
        assert client.provider_name == "anthropic"
        assert client.model_name == "claude-sonnet-4-20250514"

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_openai_provider(self, mock_settings):
        mock_settings.LLM_PROVIDER = "openai"
        mock_settings.LLM_API_KEY = "test-key"
        mock_settings.LLM_MODEL = "gpt-4o"
        client = get_llm_client()
        assert client.provider_name == "openai"
        assert client.model_name == "gpt-4o"

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_openai_compatible_requires_base_url(self, mock_settings):
        mock_settings.LLM_PROVIDER = "openai_compatible"
        mock_settings.LLM_API_KEY = ""
        mock_settings.LLM_MODEL = "llama3"
        mock_settings.LLM_BASE_URL = ""
        with pytest.raises(ValueError, match="LLM_BASE_URL is required"):
            get_llm_client()

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_openai_compatible_with_base_url(self, mock_settings):
        mock_settings.LLM_PROVIDER = "openai_compatible"
        mock_settings.LLM_API_KEY = ""
        mock_settings.LLM_MODEL = "llama3"
        mock_settings.LLM_BASE_URL = "http://localhost:11434/v1"
        client = get_llm_client()
        assert client.provider_name == "openai_compatible"
        assert client.model_name == "llama3"

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_provider_override(self, mock_settings):
        mock_settings.LLM_PROVIDER = "anthropic"
        mock_settings.LLM_API_KEY = "test-key"
        mock_settings.LLM_MODEL = "gpt-4o"
        client = get_llm_client(provider="openai")
        assert client.provider_name == "openai"

    @patch("claim_analyzer.integrations.llm.factory.app_settings")
    def test_backward_compat_claude_api_key_fallback(self, mock_settings):
        """When LLM_API_KEY is empty but CLAUDE_API_KEY is set via fallback."""
        mock_settings.LLM_PROVIDER = "anthropic"
        mock_settings.LLM_API_KEY = "from-claude-fallback"
        mock_settings.LLM_MODEL = "claude-sonnet-4-20250514"
        client = get_llm_client()
        assert client.provider_name == "anthropic"

    def test_all_providers_registered(self):
        assert "anthropic" in PROVIDER_REGISTRY
        assert "openai" in PROVIDER_REGISTRY
        assert "openai_compatible" in PROVIDER_REGISTRY
