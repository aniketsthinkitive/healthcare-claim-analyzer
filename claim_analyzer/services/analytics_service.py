import logging
from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncWeek
from django.utils import timezone

from claim_analyzer.conf import app_settings
from claim_analyzer.models import Claim, RejectionHistory, ValidationFinding

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Provides rejection analytics and trend analysis."""

    def get_rejection_summary(self, days: int = 30) -> dict:
        since = timezone.now() - timedelta(days=days)

        total_claims = Claim.objects.filter(submitted_at__gte=since).count()
        total_rejections = RejectionHistory.objects.filter(
            received_at__gte=since
        ).count()

        by_category = list(
            RejectionHistory.objects.filter(received_at__gte=since)
            .values("rejection_category")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        return {
            "period_days": days,
            "total_claims_submitted": total_claims,
            "total_rejections": total_rejections,
            "rejection_rate": (
                round(total_rejections / total_claims * 100, 2) if total_claims > 0 else 0
            ),
            "by_category": by_category,
        }

    def get_rejection_trends(self, days: int = 90) -> dict:
        since = timezone.now() - timedelta(days=days)

        trends = list(
            RejectionHistory.objects.filter(received_at__gte=since)
            .annotate(week=TruncWeek("received_at"))
            .values("week")
            .annotate(
                total=Count("id"),
                preventable=Count("id", filter=Q(was_preventable=True)),
            )
            .order_by("week")
        )

        return {"trends": trends}

    def get_validator_effectiveness(self, days: int = 30) -> dict:
        since = timezone.now() - timedelta(days=days)

        effectiveness = list(
            ValidationFinding.objects.filter(validation_result__ran_at__gte=since)
            .values("validator_name", "severity")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        return {"validators": effectiveness}

    def get_top_rejections(self, days: int = 30, limit: int = 10) -> dict:
        since = timezone.now() - timedelta(days=days)

        top = list(
            RejectionHistory.objects.filter(received_at__gte=since)
            .values("rejection_code", "rejection_reason", "rejection_category")
            .annotate(count=Count("id"))
            .order_by("-count")[:limit]
        )

        return {"top_rejections": top, "period_days": days}
