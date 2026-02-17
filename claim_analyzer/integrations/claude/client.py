import logging

from anthropic import Anthropic

from claim_analyzer.conf import app_settings
from claim_analyzer.integrations.claude.prompts import PromptTemplates
from claim_analyzer.integrations.claude.response_parser import parse_structured_response

logger = logging.getLogger(__name__)


class ClaudeHealthcareClient:
    """
    Wrapper around the Anthropic API for healthcare claim analysis.
    All methods accept de-identified claim data only.
    """

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or app_settings.CLAUDE_API_KEY
        self.model = model or app_settings.CLAUDE_MODEL
        self._client = Anthropic(api_key=self.api_key)

    def validate_coding(self, claim_data: dict) -> dict:
        prompt = PromptTemplates.coding_validation(claim_data)
        response = self._call_with_tools(
            system=PromptTemplates.SYSTEM_CODING_VALIDATOR,
            prompt=prompt,
            tools=PromptTemplates.CODING_TOOLS,
        )
        return parse_structured_response(response, "coding_validation")

    def check_coverage(self, claim_data: dict, payer_id: str) -> dict:
        prompt = PromptTemplates.coverage_check(claim_data, payer_id)
        response = self._call_with_tools(
            system=PromptTemplates.SYSTEM_COVERAGE_ANALYST,
            prompt=prompt,
            tools=PromptTemplates.COVERAGE_TOOLS,
        )
        return parse_structured_response(response, "coverage_check")

    def assess_prior_auth(self, claim_data: dict, payer_id: str) -> dict:
        prompt = PromptTemplates.prior_auth_assessment(claim_data, payer_id)
        response = self._call_with_tools(
            system=PromptTemplates.SYSTEM_PRIOR_AUTH_ADVISOR,
            prompt=prompt,
            tools=PromptTemplates.PRIOR_AUTH_TOOLS,
        )
        return parse_structured_response(response, "prior_auth")

    def analyze_rejection(self, rejection_data: dict, claim_data: dict) -> dict:
        prompt = PromptTemplates.rejection_analysis(rejection_data, claim_data)
        response = self._call_with_tools(
            system=PromptTemplates.SYSTEM_REJECTION_ANALYST,
            prompt=prompt,
            tools=PromptTemplates.REJECTION_TOOLS,
        )
        return parse_structured_response(response, "rejection_analysis")

    def _call_with_tools(self, system: str, prompt: str, tools: list) -> dict:
        message = self._client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system,
            tools=tools,
            messages=[{"role": "user", "content": prompt}],
        )
        return message
