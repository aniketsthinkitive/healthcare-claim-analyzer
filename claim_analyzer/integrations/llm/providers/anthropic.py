import logging

from claim_analyzer.integrations.llm.base import BaseLLMClient, LLMResponse

logger = logging.getLogger(__name__)


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude provider."""

    provider_name = "anthropic"

    def __init__(self, api_key: str, model: str):
        self._api_key = api_key
        self._model = model
        from anthropic import Anthropic

        self._client = Anthropic(api_key=self._api_key)

    @property
    def model_name(self) -> str:
        return self._model

    def call_with_tools(
        self,
        *,
        system: str,
        prompt: str,
        tools: list[dict],
        max_tokens: int = 4096,
    ) -> LLMResponse:
        message = self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system,
            tools=tools,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._parse_response(message)

    def _parse_response(self, message) -> LLMResponse:
        response = LLMResponse(
            model=self._model,
            provider="anthropic",
            usage={
                "input_tokens": getattr(message.usage, "input_tokens", 0),
                "output_tokens": getattr(message.usage, "output_tokens", 0),
            },
        )

        for block in message.content:
            if block.type == "tool_use":
                response.tool_name = block.name
                response.tool_input = block.input
                break
            elif block.type == "text":
                if not response.text:
                    response.text = block.text

        return response
