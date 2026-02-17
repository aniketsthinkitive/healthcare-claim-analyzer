from rest_framework import serializers

from claim_analyzer.models import ValidationFinding, ValidationResult


class ValidationFindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ValidationFinding
        fields = [
            "id",
            "validator_name",
            "validator_type",
            "severity",
            "field_name",
            "code",
            "message",
            "suggestion",
            "context",
            "line_number",
        ]


class ValidationResultSerializer(serializers.ModelSerializer):
    findings = ValidationFindingSerializer(many=True, read_only=True)

    class Meta:
        model = ValidationResult
        fields = [
            "id",
            "claim",
            "is_valid",
            "ran_at",
            "pipeline_version",
            "total_errors",
            "total_warnings",
            "duration_ms",
            "findings",
        ]
