import json
import logging

from claim_analyzer.integrations.llm.base import BaseLLMClient, LLMResponse

logger = logging.getLogger(__name__)


class OpenAIClient(BaseLLMClient):
    """OpenAI ChatGPT provider."""

    provider_name = "openai"

    def __init__(self, api_key: str, model: str):
        self._api_key = api_key
        self._model = model
        from openai import OpenAI

        self._client = OpenAI(api_key=self._api_key)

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
        openai_tools = self._convert_tools(tools)

        response = self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            tools=openai_tools,
            tool_choice="auto",
        )
        return self._parse_response(response)

    @staticmethod
    def _convert_tools(anthropic_tools: list[dict]) -> list[dict]:
        """Convert Anthropic tool format to OpenAI function-calling format."""
        openai_tools = []
        for tool in anthropic_tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool["input_schema"],
                },
            })
        return openai_tools

    def _parse_response(self, response) -> LLMResponse:
        choice = response.choices[0]
        message = choice.message

        result = LLMResponse(
            model=self._model,
            provider="openai",
            usage={
                "input_tokens": getattr(response.usage, "prompt_tokens", 0),
                "output_tokens": getattr(response.usage, "completion_tokens", 0),
            },
        )

        if message.tool_calls:
            tool_call = message.tool_calls[0]
            result.tool_name = tool_call.function.name
            result.tool_input = json.loads(tool_call.function.arguments)
        elif message.content:
            result.text = message.content

        return result
