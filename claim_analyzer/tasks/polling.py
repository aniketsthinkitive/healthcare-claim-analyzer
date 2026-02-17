from celery import shared_task


@shared_task
def poll_all_batches():
    """Poll ClaimMD for status updates on all active batches."""
    from claim_analyzer.constants import SubmissionStatus
    from claim_analyzer.models import SubmissionBatch
    from claim_analyzer.services.submission_service import SubmissionService

    active_batches = SubmissionBatch.objects.filter(
        status=SubmissionStatus.SUBMITTED,
    )

    service = SubmissionService()
    results = []
    for batch in active_batches:
        try:
            result = service.poll_status(batch)
            results.append(
                {
                    "batch_id": str(batch.id),
                    "updates": len(result.get("claims", [])),
                }
            )
        except Exception as exc:
            results.append(
                {
                    "batch_id": str(batch.id),
                    "error": str(exc),
                }
            )

    return results
