import django_filters

from claim_analyzer.models import Claim


class ClaimFilter(django_filters.FilterSet):
    status = django_filters.CharFilter(field_name="status")
    payer_id = django_filters.CharFilter(field_name="payer_id")
    billing_provider_npi = django_filters.CharFilter(field_name="billing_provider_npi")
    source_system = django_filters.CharFilter(field_name="source_system")
    created_after = django_filters.DateTimeFilter(
        field_name="created_at", lookup_expr="gte"
    )
    created_before = django_filters.DateTimeFilter(
        field_name="created_at", lookup_expr="lte"
    )
    service_date_from = django_filters.DateFilter(field_name="service_date_from")
    service_date_to = django_filters.DateFilter(field_name="service_date_to")

    class Meta:
        model = Claim
        fields = [
            "status",
            "payer_id",
            "billing_provider_npi",
            "source_system",
            "claim_type",
        ]
