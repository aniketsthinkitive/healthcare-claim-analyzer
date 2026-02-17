import json
from unittest.mock import MagicMock, patch

from claim_analyzer.integrations.llm.base import LLMResponse

SAMPLE_ANTHROPIC_TOOLS = [
    {
        "name": "report_findings",
        "description": "Report coding validation findings",
        "input_schema": {
            "type": "object",
            "properties": {
                "findings": {"type": "array", "items": {"type": "object"}},
                "summary": {"type": "string"},
            },
            "required": ["findings", "summary"],
        },
    }
]


class TestAnthropicClient:
    @patch("anthropic.Anthropic")
    def test_call_with_tools(self, mock_anthropic_cls):
        from claim_analyzer.integrations.llm.providers.anthropic import AnthropicClient

        mock_tool_block = MagicMock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.name = "report_findings"
        mock_tool_block.input = {"findings": [{"code": "X"}], "summary": "test"}

        mock_message = MagicMock()
        mock_message.content = [mock_tool_block]
        mock_message.usage.input_tokens = 100
        mock_message.usage.output_tokens = 50

        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_message
        mock_anthropic_cls.return_value = mock_client

        client = AnthropicClient(api_key="test", model="claude-test")
        response = client.call_with_tools(
            system="test system",
            prompt="test prompt",
            tools=SAMPLE_ANTHROPIC_TOOLS,
        )

        assert isinstance(response, LLMResponse)
        assert response.tool_name == "report_findings"
        assert response.tool_input["findings"][0]["code"] == "X"
        assert response.provider == "anthropic"
        assert response.model == "claude-test"
        assert response.usage["input_tokens"] == 100

    @patch("anthropic.Anthropic")
    def test_text_fallback(self, mock_anthropic_cls):
        from claim_analyzer.integrations.llm.providers.anthropic import AnthropicClient

        mock_text_block = MagicMock()
        mock_text_block.type = "text"
        mock_text_block.text = "No issues found"

        mock_message = MagicMock()
        mock_message.content = [mock_text_block]
        mock_message.usage.input_tokens = 50
        mock_message.usage.output_tokens = 10

        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_message
        mock_anthropic_cls.return_value = mock_client

        client = AnthropicClient(api_key="test", model="claude-test")
        response = client.call_with_tools(
            system="test", prompt="test", tools=SAMPLE_ANTHROPIC_TOOLS
        )

        assert response.tool_name == ""
        assert response.tool_input == {}
        assert response.text == "No issues found"


class TestOpenAIClient:
    def test_convert_tools(self):
        from claim_analyzer.integrations.llm.providers.openai import OpenAIClient

        result = OpenAIClient._convert_tools(SAMPLE_ANTHROPIC_TOOLS)

        assert len(result) == 1
        assert result[0]["type"] == "function"
        assert result[0]["function"]["name"] == "report_findings"
        assert result[0]["function"]["parameters"] == SAMPLE_ANTHROPIC_TOOLS[0]["input_schema"]

    @patch("openai.OpenAI")
    def test_call_with_tools(self, mock_openai_cls):
        from claim_analyzer.integrations.llm.providers.openai import OpenAIClient

        mock_tool_call = MagicMock()
        mock_tool_call.function.name = "report_findings"
        mock_tool_call.function.arguments = json.dumps(
            {"findings": [{"code": "Y"}], "summary": "ok"}
        )

        mock_message = MagicMock()
        mock_message.tool_calls = [mock_tool_call]
        mock_message.content = None

        mock_choice = MagicMock()
        mock_choice.message = mock_message

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage.prompt_tokens = 80
        mock_response.usage.completion_tokens = 30

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_cls.return_value = mock_client

        client = OpenAIClient(api_key="test", model="gpt-4o")
        response = client.call_with_tools(
            system="test", prompt="test", tools=SAMPLE_ANTHROPIC_TOOLS
        )

        assert isinstance(response, LLMResponse)
        assert response.tool_name == "report_findings"
        assert response.tool_input["findings"][0]["code"] == "Y"
        assert response.provider == "openai"

    @patch("openai.OpenAI")
    def test_text_fallback_when_no_tool_calls(self, mock_openai_cls):
        from claim_analyzer.integrations.llm.providers.openai import OpenAIClient

        mock_message = MagicMock()
        mock_message.tool_calls = None
        mock_message.content = "Plain text response"

        mock_choice = MagicMock()
        mock_choice.message = mock_message

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage.prompt_tokens = 50
        mock_response.usage.completion_tokens = 10

        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_cls.return_value = mock_client

        client = OpenAIClient(api_key="test", model="gpt-4o")
        response = client.call_with_tools(
            system="test", prompt="test", tools=SAMPLE_ANTHROPIC_TOOLS
        )

        assert response.text == "Plain text response"
        assert response.tool_input == {}


class TestOpenAICompatibleClient:
    def test_convert_tools(self):
        from claim_analyzer.integrations.llm.providers.openai_compatible import (
            OpenAICompatibleClient,
        )

        result = OpenAICompatibleClient._convert_tools(SAMPLE_ANTHROPIC_TOOLS)
        assert result[0]["type"] == "function"
        assert result[0]["function"]["name"] == "report_findings"

    @patch("openai.OpenAI")
    def test_text_fallback_on_tool_use_failure(self, mock_openai_cls):
        from claim_analyzer.integrations.llm.providers.openai_compatible import (
            OpenAICompatibleClient,
        )

        # First call (with tools) raises, second call (text fallback) succeeds
        mock_message = MagicMock()
        mock_message.content = json.dumps({"findings": [], "summary": "ok"})

        mock_choice = MagicMock()
        mock_choice.message = mock_message

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [
            Exception("Tool use not supported"),
            mock_response,
        ]
        mock_openai_cls.return_value = mock_client

        client = OpenAICompatibleClient(
            api_key="not-needed",
            model="llama3",
            base_url="http://localhost:11434/v1",
        )
        response = client.call_with_tools(
            system="test", prompt="test", tools=SAMPLE_ANTHROPIC_TOOLS
        )

        assert response.provider == "openai_compatible"
        assert response.tool_input == {"findings": [], "summary": "ok"}
        assert response.tool_name == "report_findings"
