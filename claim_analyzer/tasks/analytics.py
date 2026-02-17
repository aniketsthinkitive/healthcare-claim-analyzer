import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def analyze_rejection_patterns():
    """Nightly task to identify rejection patterns from history."""
    from datetime import timedelta

    from django.db.models import Count
    from django.utils import timezone

    from claim_analyzer.conf import app_settings
    from claim_analyzer.models import RejectionHistory, RejectionPattern

    lookback = app_settings.REJECTION_ANALYSIS_LOOKBACK_DAYS
    since = timezone.now() - timedelta(days=lookback)

    # Find frequent rejection code + payer combinations
    patterns = (
        RejectionHistory.objects.filter(received_at__gte=since)
        .values("rejection_code", "rejection_category", "payer_id")
        .annotate(count=Count("id"))
        .filter(count__gte=3)
        .order_by("-count")
    )

    created_count = 0
    for pattern_data in patterns:
        pattern, created = RejectionPattern.objects.update_or_create(
            rejection_code=pattern_data["rejection_code"],
            payer_id=pattern_data["payer_id"],
            defaults={
                "name": (
                    f"{pattern_data['rejection_category']} - "
                    f"Code {pattern_data['rejection_code']} "
                    f"(Payer: {pattern_data['payer_id'] or 'ALL'})"
                ),
                "description": (
                    f"Rejection code {pattern_data['rejection_code']} occurred "
                    f"{pattern_data['count']} times in the last {lookback} days"
                ),
                "frequency": pattern_data["count"],
                "first_seen": since,
                "last_seen": timezone.now(),
                "auto_generated": True,
            },
        )
        if created:
            created_count += 1

    logger.info(
        "Rejection pattern analysis complete: %d patterns found, %d new",
        len(patterns),
        created_count,
    )
    return {"patterns_found": len(patterns), "new_patterns": created_count}
