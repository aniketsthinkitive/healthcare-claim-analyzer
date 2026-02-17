import importlib
import logging

from claim_analyzer.conf import app_settings
from claim_analyzer.exceptions import APIKeyMissingError
from claim_analyzer.integrations.llm.base import BaseLLMClient

logger = logging.getLogger(__name__)

PROVIDER_REGISTRY: dict[str, tuple[str, str]] = {
    "anthropic": (
        "claim_analyzer.integrations.llm.providers.anthropic",
        "AnthropicClient",
    ),
    "openai": (
        "claim_analyzer.integrations.llm.providers.openai",
        "OpenAIClient",
    ),
    "openai_compatible": (
        "claim_analyzer.integrations.llm.providers.openai_compatible",
        "OpenAICompatibleClient",
    ),
}


def get_llm_client(provider: str | None = None) -> BaseLLMClient:
    """
    Construct and return the configured LLM client.

    Args:
        provider: Override the configured provider. If None, reads from
                  app_settings.LLM_PROVIDER.

    Returns:
        A BaseLLMClient implementation.

    Raises:
        APIKeyMissingError: If the provider's API key is not set.
        ValueError: If the provider name is not registered.
    """
    provider = provider or app_settings.LLM_PROVIDER

    if provider not in PROVIDER_REGISTRY:
        raise ValueError(
            f"Unknown LLM provider '{provider}'. "
            f"Available: {', '.join(PROVIDER_REGISTRY)}"
        )

    api_key = app_settings.LLM_API_KEY
    if not api_key and provider != "openai_compatible":
        raise APIKeyMissingError(
            f"LLM_API_KEY is required for provider '{provider}'. "
            "Set CLAIM_ANALYZER_LLM_API_KEY in your .env file."
        )

    model = app_settings.LLM_MODEL

    module_path, class_name = PROVIDER_REGISTRY[provider]
    module = importlib.import_module(module_path)
    client_cls = getattr(module, class_name)

    if provider == "openai_compatible":
        base_url = app_settings.LLM_BASE_URL
        if not base_url:
            raise ValueError(
                "CLAIM_ANALYZER_LLM_BASE_URL is required for openai_compatible provider"
            )
        return client_cls(
            api_key=api_key or "not-needed", model=model, base_url=base_url
        )

    return client_cls(api_key=api_key, model=model)
