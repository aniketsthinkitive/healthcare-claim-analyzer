import json
import logging

from claim_analyzer.integrations.claude.prompts import PromptTemplates
from claim_analyzer.integrations.llm.base import BaseLLMClient, LLMResponse

logger = logging.getLogger(__name__)


class HealthcareLLMClient:
    """
    Provider-agnostic healthcare claim analysis client.

    Composes any BaseLLMClient implementation with the deidentifier and
    prompt templates to provide domain-level operations.
    """

    def __init__(self, llm_client: BaseLLMClient):
        self._client = llm_client

    @property
    def model(self) -> str:
        return self._client.model_name

    @property
    def provider(self) -> str:
        return self._client.provider_name

    def validate_coding(self, claim_data: dict) -> dict:
        prompt = PromptTemplates.coding_validation(claim_data)
        response = self._client.call_with_tools(
            system=PromptTemplates.SYSTEM_CODING_VALIDATOR,
            prompt=prompt,
            tools=PromptTemplates.CODING_TOOLS,
        )
        return self._extract_result(response)

    def check_coverage(self, claim_data: dict, payer_id: str) -> dict:
        prompt = PromptTemplates.coverage_check(claim_data, payer_id)
        response = self._client.call_with_tools(
            system=PromptTemplates.SYSTEM_COVERAGE_ANALYST,
            prompt=prompt,
            tools=PromptTemplates.COVERAGE_TOOLS,
        )
        return self._extract_result(response)

    def assess_prior_auth(self, claim_data: dict, payer_id: str) -> dict:
        prompt = PromptTemplates.prior_auth_assessment(claim_data, payer_id)
        response = self._client.call_with_tools(
            system=PromptTemplates.SYSTEM_PRIOR_AUTH_ADVISOR,
            prompt=prompt,
            tools=PromptTemplates.PRIOR_AUTH_TOOLS,
        )
        return self._extract_result(response)

    def analyze_rejection(self, rejection_data: dict, claim_data: dict) -> dict:
        prompt = PromptTemplates.rejection_analysis(rejection_data, claim_data)
        response = self._client.call_with_tools(
            system=PromptTemplates.SYSTEM_REJECTION_ANALYST,
            prompt=prompt,
            tools=PromptTemplates.REJECTION_TOOLS,
        )
        return self._extract_result(response)

    @staticmethod
    def _extract_result(response: LLMResponse) -> dict:
        """Extract structured result from LLMResponse."""
        if response.tool_input:
            return response.tool_input

        if response.text:
            try:
                return json.loads(response.text)
            except (json.JSONDecodeError, ValueError):
                return {"findings": [], "summary": response.text}

        return {"findings": [], "summary": ""}
