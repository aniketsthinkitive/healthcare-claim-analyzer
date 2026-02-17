from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from claim_analyzer.api.filters import ClaimFilter
from rest_framework.permissions import AllowAny

from claim_analyzer.api.serializers.claim import (
    ClaimDetailSerializer,
    ClaimSerializer,
)
from claim_analyzer.api.serializers.validation import ValidationResultSerializer
from claim_analyzer.models import Claim
from claim_analyzer.services.validation_service import ValidationService


class ClaimViewSet(viewsets.ModelViewSet):
    """CRUD and workflow operations on healthcare claims."""

    queryset = Claim.objects.prefetch_related("lines").all()
    serializer_class = ClaimSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_class = ClaimFilter

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ClaimDetailSerializer
        return ClaimSerializer

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        """Trigger validation pipeline on a claim."""
        claim = self.get_object()
        include_ai = request.data.get("include_ai", False)
        async_mode = request.data.get("async", True)

        if async_mode:
            from claim_analyzer.tasks.validation import validate_claim_task

            task = validate_claim_task.delay(str(claim.pk), include_ai=include_ai)
            return Response(
                {"task_id": task.id, "status": "queued"},
                status=status.HTTP_202_ACCEPTED,
            )
        else:
            service = ValidationService()
            result = service.validate_claim(claim, include_ai=include_ai)
            return Response(
                {
                    "is_valid": result.is_valid,
                    "total_errors": result.total_errors,
                    "total_warnings": result.total_warnings,
                    "findings": [
                        {
                            "code": f.code,
                            "severity": f.severity,
                            "message": f.message,
                            "suggestion": f.suggestion,
                            "field_name": f.field_name,
                            "line_number": f.line_number,
                        }
                        for f in result.all_findings
                    ],
                }
            )

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Submit a validated claim to ClaimMD."""
        claim = self.get_object()
        if not claim.is_submittable:
            return Response(
                {
                    "error": f"Claim status '{claim.status}' is not submittable. "
                    "Run validation first."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        from claim_analyzer.tasks.submission import submit_claims_task

        task = submit_claims_task.delay([str(claim.pk)])
        return Response(
            {"task_id": task.id, "status": "queued"},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=["post"], url_path="eligibility")
    def check_eligibility(self, request, pk=None):
        """Run real-time eligibility check for this claim's subscriber."""
        claim = self.get_object()
        from claim_analyzer.tasks.eligibility import check_eligibility_task

        task = check_eligibility_task.delay(str(claim.pk))
        return Response(
            {"task_id": task.id, "status": "queued"},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=["get"])
    def validations(self, request, pk=None):
        """List validation results for a claim."""
        claim = self.get_object()
        results = claim.validation_results.prefetch_related("findings").all()
        serializer = ValidationResultSerializer(results, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["post"], url_path="batch-validate")
    def batch_validate(self, request):
        """Validate multiple claims."""
        claim_ids = request.data.get("claim_ids", [])
        include_ai = request.data.get("include_ai", False)
        if not claim_ids:
            return Response(
                {"error": "claim_ids is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from claim_analyzer.tasks.validation import validate_claim_task

        task_ids = []
        for cid in claim_ids:
            task = validate_claim_task.delay(str(cid), include_ai=include_ai)
            task_ids.append(task.id)

        return Response(
            {"task_ids": task_ids, "count": len(task_ids), "status": "queued"},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=False, methods=["post"], url_path="batch-submit")
    def batch_submit(self, request):
        """Submit multiple validated claims."""
        claim_ids = request.data.get("claim_ids", [])
        if not claim_ids:
            return Response(
                {"error": "claim_ids is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from claim_analyzer.tasks.submission import submit_claims_task

        task = submit_claims_task.delay(claim_ids)
        return Response(
            {"task_id": task.id, "status": "queued"},
            status=status.HTTP_202_ACCEPTED,
        )
