from celery import shared_task


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_eligibility_task(self, claim_id: str):
    """Async eligibility check for a claim."""
    from claim_analyzer.models import Claim
    from claim_analyzer.services.eligibility_service import EligibilityService

    try:
        claim = Claim.objects.get(pk=claim_id)
        service = EligibilityService()
        check = service.check_for_claim(claim)
        return {
            "claim_id": str(claim_id),
            "is_eligible": check.is_eligible,
            "checked_at": str(check.checked_at) if check.checked_at else None,
        }
    except Exception as exc:
        self.retry(exc=exc)
