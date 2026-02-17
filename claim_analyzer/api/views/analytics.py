from rest_framework.response import Response
from rest_framework.views import APIView

from claim_analyzer.services.analytics_service import AnalyticsService


class RejectionSummaryView(APIView):
    """GET /api/v1/analytics/rejection-summary/"""

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        service = AnalyticsService()
        return Response(service.get_rejection_summary(days))


class RejectionTrendsView(APIView):
    """GET /api/v1/analytics/rejection-trends/"""

    def get(self, request):
        days = int(request.query_params.get("days", 90))
        service = AnalyticsService()
        return Response(service.get_rejection_trends(days))


class ValidatorEffectivenessView(APIView):
    """GET /api/v1/analytics/validator-effectiveness/"""

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        service = AnalyticsService()
        return Response(service.get_validator_effectiveness(days))


class TopRejectionsView(APIView):
    """GET /api/v1/analytics/top-rejections/"""

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        limit = int(request.query_params.get("limit", 10))
        service = AnalyticsService()
        return Response(service.get_top_rejections(days, limit))
