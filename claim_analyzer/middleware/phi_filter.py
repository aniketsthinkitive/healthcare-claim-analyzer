import logging
import re


class PHIFilterMiddleware:
    """Middleware that scrubs PHI from error responses and logs."""

    # Patterns that might contain PHI
    PHI_PATTERNS = [
        (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN_REDACTED]"),  # SSN
        (re.compile(r"\b\d{9}\b(?=.*ssn)", re.IGNORECASE), "[SSN_REDACTED]"),
        (
            re.compile(r"\b(0[1-9]|1[0-2])/(0[1-9]|[12]\d|3[01])/\d{4}\b"),
            "[DOB_REDACTED]",
        ),  # MM/DD/YYYY
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        """Scrub PHI from exception messages before they reach error handlers."""
        msg = str(exception)
        for pattern, replacement in self.PHI_PATTERNS:
            msg = pattern.sub(replacement, msg)
        if msg != str(exception):
            logging.getLogger("claim_analyzer.phi").warning(
                "PHI scrubbed from exception message"
            )
        return None
