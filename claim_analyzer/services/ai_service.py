import logging

from claim_analyzer.conf import app_settings
from claim_analyzer.exceptions import APIKeyMissingError

logger = logging.getLogger(__name__)


class AIService:
    """Orchestrates AI-powered claim analysis using the configured LLM provider."""

    def __init__(self, client=None):
        self._client = client

    @property
    def client(self):
        if self._client is None:
            if not app_settings.LLM_API_KEY:
                raise APIKeyMissingError(
                    "LLM_API_KEY is required for AI-powered validation. "
                    "Set CLAIM_ANALYZER_LLM_API_KEY (or CLAUDE_API_KEY) in your .env file."
                )
            from claim_analyzer.integrations.llm import get_llm_client
            from claim_analyzer.integrations.llm.healthcare_client import HealthcareLLMClient

            self._client = HealthcareLLMClient(get_llm_client())
        return self._client

    def validate_coding(self, claim) -> dict:
        from claim_analyzer.integrations.claude.deidentifier import ClaimDeidentifier

        deidentifier = ClaimDeidentifier()
        claim_data = deidentifier.deidentify(claim)
        return self.client.validate_coding(claim_data)

    def check_coverage(self, claim) -> dict:
        from claim_analyzer.integrations.claude.deidentifier import ClaimDeidentifier

        deidentifier = ClaimDeidentifier()
        claim_data = deidentifier.deidentify(claim)
        return self.client.check_coverage(claim_data, claim.payer_id)

    def assess_prior_auth(self, claim) -> dict:
        from claim_analyzer.integrations.claude.deidentifier import ClaimDeidentifier

        deidentifier = ClaimDeidentifier()
        claim_data = deidentifier.deidentify(claim)
        return self.client.assess_prior_auth(claim_data, claim.payer_id)

    def analyze_rejection(self, rejection, claim) -> dict:
        from claim_analyzer.integrations.claude.deidentifier import ClaimDeidentifier

        deidentifier = ClaimDeidentifier()
        claim_data = deidentifier.deidentify(claim)
        rejection_data = {
            "code": rejection.rejection_code,
            "reason": rejection.rejection_reason,
            "category": rejection.rejection_category,
            "payer_id": rejection.payer_id,
        }
        return self.client.analyze_rejection(rejection_data, claim_data)
