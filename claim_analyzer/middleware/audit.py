import logging
import re

from claim_analyzer.models import AuditLog

logger = logging.getLogger(__name__)

UUID_PATTERN = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


class PHIAuditMiddleware:
    """Middleware that logs access to PHI-containing endpoints."""

    PHI_URL_PATTERNS = ["/api/v1/claims/", "/api/v1/eligibility/"]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if any(request.path.startswith(p) for p in self.PHI_URL_PATTERNS):
            action = self._method_to_action(request.method)
            if action:
                try:
                    AuditLog.objects.create(
                        user=request.user if request.user.is_authenticated else None,
                        action=action,
                        resource_type=self._extract_resource_type(request.path),
                        resource_id=self._extract_resource_id(request.path),
                        ip_address=self._get_client_ip(request),
                        user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
                        description=f"{request.method} {request.path}",
                    )
                except Exception:
                    logger.exception("Failed to create audit log entry")

        return response

    @staticmethod
    def _method_to_action(method: str) -> str | None:
        return {
            "GET": "READ",
            "POST": "CREATE",
            "PUT": "UPDATE",
            "PATCH": "UPDATE",
            "DELETE": "DELETE",
        }.get(method)

    @staticmethod
    def _get_client_ip(request):
        x_forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        return (
            x_forwarded.split(",")[0].strip()
            if x_forwarded
            else request.META.get("REMOTE_ADDR")
        )

    @staticmethod
    def _extract_resource_type(path: str) -> str:
        parts = path.strip("/").split("/")
        for i, part in enumerate(parts):
            if part == "v1" and i + 1 < len(parts):
                return parts[i + 1].rstrip("s").capitalize()
        return "Unknown"

    @staticmethod
    def _extract_resource_id(path: str) -> str:
        match = UUID_PATTERN.search(path)
        return match.group(0) if match else ""
