from django.urls import include, path
from rest_framework.routers import DefaultRouter

from claim_analyzer.api.views.analytics import (
    RejectionSummaryView,
    RejectionTrendsView,
    TopRejectionsView,
    ValidatorEffectivenessView,
)
from claim_analyzer.api.views.claim import ClaimViewSet

app_name = "claim_analyzer"

router = DefaultRouter()
router.register(r"claims", ClaimViewSet, basename="claim")

urlpatterns = [
    path("api/v1/", include(router.urls)),
    path(
        "api/v1/analytics/rejection-summary/",
        RejectionSummaryView.as_view(),
        name="rejection-summary",
    ),
    path(
        "api/v1/analytics/rejection-trends/",
        RejectionTrendsView.as_view(),
        name="rejection-trends",
    ),
    path(
        "api/v1/analytics/validator-effectiveness/",
        ValidatorEffectivenessView.as_view(),
        name="validator-effectiveness",
    ),
    path(
        "api/v1/analytics/top-rejections/",
        TopRejectionsView.as_view(),
        name="top-rejections",
    ),
]
