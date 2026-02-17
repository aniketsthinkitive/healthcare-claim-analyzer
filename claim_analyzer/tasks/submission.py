from celery import shared_task


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    acks_late=True,
)
def submit_claims_task(self, claim_ids: list[str]):
    """Async claim submission to ClaimMD."""
    from claim_analyzer.services.submission_service import SubmissionService

    try:
        service = SubmissionService()
        batch = service.submit_claims(claim_ids)
        return {
            "batch_id": str(batch.id),
            "status": batch.status,
            "claim_count": batch.claim_count,
        }
    except Exception as exc:
        self.retry(exc=exc)
