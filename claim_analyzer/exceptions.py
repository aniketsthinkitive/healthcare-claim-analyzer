class ClaimAnalyzerError(Exception):
    """Base exception for claim_analyzer app."""


class ValidationPipelineError(ClaimAnalyzerError):
    """Raised when the validation pipeline encounters an unrecoverable error."""


class ClaimNotSubmittableError(ClaimAnalyzerError):
    """Raised when attempting to submit a claim that hasn't passed validation."""


class IntegrationError(ClaimAnalyzerError):
    """Base exception for external integration errors."""


class APIKeyMissingError(IntegrationError):
    """Raised when a required API key is not configured."""
