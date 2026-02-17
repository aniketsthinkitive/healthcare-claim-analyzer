import pytest

from claim_analyzer.integrations.llm.base import BaseLLMClient, LLMResponse


class TestLLMResponse:
    def test_default_values(self):
        response = LLMResponse()
        assert response.tool_name == ""
        assert response.tool_input == {}
        assert response.text == ""
        assert response.model == ""
        assert response.provider == ""
        assert response.usage == {}

    def test_with_tool_input(self):
        response = LLMResponse(
            tool_name="report_findings",
            tool_input={"findings": [{"code": "X"}], "summary": "test"},
            model="claude-sonnet-4-20250514",
            provider="anthropic",
        )
        assert response.tool_name == "report_findings"
        assert response.tool_input["findings"][0]["code"] == "X"
        assert response.provider == "anthropic"

    def test_with_text_fallback(self):
        response = LLMResponse(
            text='{"findings": []}',
            model="llama3",
            provider="openai_compatible",
        )
        assert response.text == '{"findings": []}'
        assert response.tool_input == {}

    def test_mutable_default_isolation(self):
        """Ensure default_factory prevents shared mutable state."""
        r1 = LLMResponse()
        r2 = LLMResponse()
        r1.tool_input["key"] = "value"
        assert "key" not in r2.tool_input


class TestBaseLLMClient:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            BaseLLMClient()

    def test_concrete_subclass_requires_methods(self):
        class IncompleteClient(BaseLLMClient):
            pass

        with pytest.raises(TypeError):
            IncompleteClient()

    def test_concrete_subclass_works(self):
        class MockClient(BaseLLMClient):
            provider_name = "mock"

            def call_with_tools(self, *, system, prompt, tools, max_tokens=4096):
                return LLMResponse(
                    tool_name="test",
                    tool_input={"findings": []},
                    model="mock-1",
                    provider="mock",
                )

            @property
            def model_name(self):
                return "mock-1"

        client = MockClient()
        assert client.provider_name == "mock"
        assert client.model_name == "mock-1"

        response = client.call_with_tools(
            system="test", prompt="test", tools=[]
        )
        assert isinstance(response, LLMResponse)
        assert response.tool_name == "test"
