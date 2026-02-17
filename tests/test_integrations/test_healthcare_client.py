

from claim_analyzer.integrations.llm.base import BaseLLMClient, LLMResponse
from claim_analyzer.integrations.llm.healthcare_client import HealthcareLLMClient


class MockLLMClient(BaseLLMClient):
    """Mock LLM client for testing HealthcareLLMClient."""

    provider_name = "mock"

    def __init__(self, response: LLMResponse | None = None):
        self._response = response or LLMResponse(
            tool_name="report_findings",
            tool_input={"findings": [], "summary": "No issues"},
            model="mock-1",
            provider="mock",
        )

    @property
    def model_name(self) -> str:
        return "mock-1"

    def call_with_tools(self, *, system, prompt, tools, max_tokens=4096):
        return self._response


class TestHealthcareLLMClient:
    def setup_method(self):
        self.mock_llm = MockLLMClient()
        self.client = HealthcareLLMClient(self.mock_llm)

    def test_model_property(self):
        assert self.client.model == "mock-1"

    def test_provider_property(self):
        assert self.client.provider == "mock"

    def test_validate_coding(self):
        result = self.client.validate_coding({"diagnosis_codes": [], "lines": []})
        assert result["findings"] == []
        assert result["summary"] == "No issues"

    def test_check_coverage(self):
        result = self.client.check_coverage(
            {"diagnosis_codes": [], "lines": []}, "BCBS01"
        )
        assert "findings" in result

    def test_assess_prior_auth(self):
        result = self.client.assess_prior_auth(
            {"diagnosis_codes": [], "lines": []}, "AETNA01"
        )
        assert "findings" in result

    def test_analyze_rejection(self):
        result = self.client.analyze_rejection(
            {"code": "16", "reason": "Coding error", "category": "CODING", "payer_id": "P1"},
            {"diagnosis_codes": [], "lines": []},
        )
        assert "findings" in result

    def test_extract_result_with_tool_input(self):
        response = LLMResponse(
            tool_name="report_findings",
            tool_input={"findings": [{"code": "A"}], "summary": "found"},
        )
        result = HealthcareLLMClient._extract_result(response)
        assert result["findings"][0]["code"] == "A"

    def test_extract_result_with_json_text(self):
        response = LLMResponse(
            text='{"findings": [{"code": "B"}], "summary": "parsed"}',
        )
        result = HealthcareLLMClient._extract_result(response)
        assert result["findings"][0]["code"] == "B"

    def test_extract_result_with_plain_text(self):
        response = LLMResponse(text="I found no issues.")
        result = HealthcareLLMClient._extract_result(response)
        assert result["findings"] == []
        assert result["summary"] == "I found no issues."

    def test_extract_result_empty(self):
        response = LLMResponse()
        result = HealthcareLLMClient._extract_result(response)
        assert result == {"findings": [], "summary": ""}

    def test_validate_coding_with_findings(self):
        mock_llm = MockLLMClient(
            response=LLMResponse(
                tool_name="report_findings",
                tool_input={
                    "findings": [
                        {
                            "code": "CODING_MISMATCH",
                            "severity": "error",
                            "message": "Dx-Px mismatch",
                            "confidence": 0.95,
                        }
                    ],
                    "summary": "Found coding issue",
                },
                model="mock-1",
                provider="mock",
            )
        )
        client = HealthcareLLMClient(mock_llm)
        result = client.validate_coding({"diagnosis_codes": ["A01.0"], "lines": []})
        assert len(result["findings"]) == 1
        assert result["findings"][0]["code"] == "CODING_MISMATCH"
