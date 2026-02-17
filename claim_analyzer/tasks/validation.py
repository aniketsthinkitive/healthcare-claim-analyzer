from celery import shared_task


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    reject_on_worker_lost=True,
)
def validate_claim_task(self, claim_id: str, include_ai: bool = False):
    """Async claim validation."""
    from claim_analyzer.models import Claim
    from claim_analyzer.services.validation_service import ValidationService

    try:
        claim = Claim.objects.get(pk=claim_id)
        service = ValidationService()
        result = service.validate_claim(claim, include_ai=include_ai)
        return {
            "claim_id": str(claim_id),
            "is_valid": result.is_valid,
            "total_errors": result.total_errors,
            "total_warnings": result.total_warnings,
            "duration_ms": result.duration_ms,
        }
    except Exception as exc:
        self.retry(exc=exc)
