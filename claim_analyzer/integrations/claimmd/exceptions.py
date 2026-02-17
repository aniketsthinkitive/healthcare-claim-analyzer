from claim_analyzer.exceptions import IntegrationError


class ClaimMDError(IntegrationError):
    """Base exception for ClaimMD integration errors."""


class ClaimMDRateLimitError(ClaimMDError):
    """Raised when ClaimMD rate limit is exceeded."""


class ClaimMDAuthError(ClaimMDError):
    """Raised when ClaimMD authentication fails."""
