from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


class ClaimAnalyzerSettings:
    """
    Centralized settings for the claim_analyzer app.
    Host projects override these by setting CLAIM_ANALYZER_*
    in their Django settings.
    """

    @property
    def CLAIMMD_API_BASE_URL(self):
        return getattr(settings, "CLAIM_ANALYZER_CLAIMMD_API_BASE_URL", "https://svc.claim.md")

    @property
    def CLAIMMD_ACCOUNT_KEY(self):
        return getattr(settings, "CLAIM_ANALYZER_CLAIMMD_ACCOUNT_KEY", "")

    @property
    def CLAIMMD_RATE_LIMIT(self):
        return getattr(settings, "CLAIM_ANALYZER_CLAIMMD_RATE_LIMIT", 100)

    @property
    def CLAUDE_API_KEY(self):
        return getattr(settings, "CLAIM_ANALYZER_CLAUDE_API_KEY", "")

    @property
    def CLAUDE_MODEL(self):
        return getattr(settings, "CLAIM_ANALYZER_CLAUDE_MODEL", "claude-sonnet-4-20250514")

    @property
    def CLAUDE_HEALTHCARE_ENABLED(self):
        return getattr(settings, "CLAIM_ANALYZER_CLAUDE_HEALTHCARE_ENABLED", False)

    @property
    def ENCRYPTION_KEY(self):
        val = getattr(settings, "CLAIM_ANALYZER_ENCRYPTION_KEY", None)
        if val is None:
            raise ImproperlyConfigured(
                "CLAIM_ANALYZER_ENCRYPTION_KEY is required for PHI encryption"
            )
        return val

    @property
    def VALIDATION_PIPELINE(self):
        return getattr(
            settings,
            "CLAIM_ANALYZER_VALIDATION_PIPELINE",
            [
                "claim_analyzer.validators.rule_based.completeness.CompletenessValidator",
                "claim_analyzer.validators.rule_based.npi.NPIValidator",
                "claim_analyzer.validators.rule_based.subscriber.SubscriberIDValidator",
                "claim_analyzer.validators.rule_based.demographics.DemographicsValidator",
                "claim_analyzer.validators.rule_based.coding.CodingValidator",
                "claim_analyzer.validators.rule_based.monetary.MonetaryValidator",
                "claim_analyzer.validators.rule_based.duplicate.DuplicateValidator",
                "claim_analyzer.validators.rule_based.timely_filing.TimelyFilingValidator",
            ],
        )

    @property
    def AI_VALIDATION_PIPELINE(self):
        return getattr(
            settings,
            "CLAIM_ANALYZER_AI_VALIDATION_PIPELINE",
            [
                "claim_analyzer.validators.ai_powered.code_validation.CodeValidationAI",
                "claim_analyzer.validators.ai_powered.coverage_check.CoverageCheckAI",
                "claim_analyzer.validators.ai_powered.prior_auth.PriorAuthAI",
            ],
        )

    # --- Provider-agnostic LLM settings (with backward-compat fallbacks) ---

    @property
    def LLM_PROVIDER(self):
        """Which LLM provider to use: 'anthropic', 'openai', 'openai_compatible'."""
        return getattr(settings, "CLAIM_ANALYZER_LLM_PROVIDER", "anthropic")

    @property
    def LLM_API_KEY(self):
        """API key for the configured LLM provider. Falls back to CLAUDE_API_KEY."""
        val = getattr(settings, "CLAIM_ANALYZER_LLM_API_KEY", "")
        if not val:
            val = self.CLAUDE_API_KEY
        return val

    @property
    def LLM_MODEL(self):
        """Model name for the configured LLM provider. Falls back to CLAUDE_MODEL."""
        val = getattr(settings, "CLAIM_ANALYZER_LLM_MODEL", "")
        if not val:
            val = self.CLAUDE_MODEL
        return val

    @property
    def LLM_BASE_URL(self):
        """Base URL for openai_compatible provider (Ollama, vLLM, etc.)."""
        return getattr(settings, "CLAIM_ANALYZER_LLM_BASE_URL", "")

    @property
    def LLM_ENABLED(self):
        """Whether AI/LLM validation is enabled."""
        val = getattr(settings, "CLAIM_ANALYZER_LLM_ENABLED", None)
        if val is None:
            return self.CLAUDE_HEALTHCARE_ENABLED
        return val

    @property
    def POLLING_INTERVAL_SECONDS(self):
        return getattr(settings, "CLAIM_ANALYZER_POLLING_INTERVAL_SECONDS", 300)

    @property
    def REJECTION_ANALYSIS_LOOKBACK_DAYS(self):
        return getattr(settings, "CLAIM_ANALYZER_REJECTION_ANALYSIS_LOOKBACK_DAYS", 90)


app_settings = ClaimAnalyzerSettings()
