import json
import logging

from claim_analyzer.integrations.llm.base import BaseLLMClient, LLMResponse

logger = logging.getLogger(__name__)


class OpenAICompatibleClient(BaseLLMClient):
    """
    Generic provider for OpenAI-compatible APIs (Ollama, vLLM, LM Studio, etc.).

    Falls back to text-only mode with JSON schema in the prompt when tool-use
    is not supported by the target model.
    """

    provider_name = "openai_compatible"

    def __init__(self, api_key: str, model: str, base_url: str):
        self._api_key = api_key
        self._model = model
        self._base_url = base_url
        from openai import OpenAI

        self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)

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

        try:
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
        except Exception:
            logger.info(
                "Tool use failed for %s, falling back to text-only mode",
                self._model,
            )
            return self._call_text_fallback(system, prompt, tools, max_tokens)

    def _call_text_fallback(
        self,
        system: str,
        prompt: str,
        tools: list[dict],
        max_tokens: int,
    ) -> LLMResponse:
        """Call without tools, asking for JSON output in the prompt."""
        tool = tools[0] if tools else {}
        schema_hint = json.dumps(tool.get("input_schema", {}), indent=2)
        augmented_prompt = (
            f"{prompt}\n\n"
            f"Respond ONLY with valid JSON matching this schema:\n{schema_hint}"
        )

        response = self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": augmented_prompt},
            ],
        )

        result = LLMResponse(model=self._model, provider="openai_compatible")
        text = response.choices[0].message.content or ""
        result.text = text

        try:
            result.tool_input = json.loads(text)
            result.tool_name = tool.get("name", "")
        except (json.JSONDecodeError, ValueError):
            logger.warning("Could not parse JSON from text-only LLM response")

        return result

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

        result = LLMResponse(model=self._model, provider="openai_compatible")

        if message.tool_calls:
            tool_call = message.tool_calls[0]
            result.tool_name = tool_call.function.name
            result.tool_input = json.loads(tool_call.function.arguments)
        elif message.content:
            result.text = message.content

        return result
