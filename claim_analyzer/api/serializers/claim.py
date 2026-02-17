from rest_framework import serializers

from claim_analyzer.models import Claim, ClaimLine


class ClaimLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClaimLine
        fields = [
            "id",
            "line_number",
            "procedure_code",
            "procedure_code_type",
            "modifier_1",
            "modifier_2",
            "modifier_3",
            "modifier_4",
            "diagnosis_pointers",
            "charge_amount",
            "unit_count",
            "unit_type",
            "service_date_from",
            "service_date_to",
            "place_of_service",
            "revenue_code",
            "ndc_code",
            "rendering_provider_npi",
        ]


class ClaimSerializer(serializers.ModelSerializer):
    lines = ClaimLineSerializer(many=True, required=False)

    class Meta:
        model = Claim
        fields = [
            "id",
            "patient_control_number",
            "claimmd_id",
            "status",
            "claim_type",
            "subscriber_id",
            "subscriber_first_name",
            "subscriber_last_name",
            "subscriber_dob",
            "subscriber_gender",
            "subscriber_city",
            "subscriber_state",
            "subscriber_zip",
            "patient_relationship",
            "patient_first_name",
            "patient_last_name",
            "patient_dob",
            "patient_gender",
            "payer_id",
            "payer_name",
            "group_number",
            "billing_provider_npi",
            "billing_provider_tax_id",
            "billing_provider_name",
            "billing_provider_taxonomy",
            "rendering_provider_npi",
            "total_charge_amount",
            "patient_paid_amount",
            "facility_code",
            "frequency_code",
            "prior_auth_number",
            "referral_number",
            "service_date_from",
            "service_date_to",
            "admission_date",
            "diagnosis_codes",
            "source_system",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "claimmd_id", "status", "created_at", "updated_at"]

    def create(self, validated_data):
        lines_data = validated_data.pop("lines", [])
        claim = Claim.objects.create(**validated_data)
        for line_data in lines_data:
            ClaimLine.objects.create(claim=claim, **line_data)
        return claim

    def update(self, instance, validated_data):
        lines_data = validated_data.pop("lines", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if lines_data is not None:
            instance.lines.all().delete()
            for line_data in lines_data:
                ClaimLine.objects.create(claim=instance, **line_data)

        return instance


class ClaimDetailSerializer(ClaimSerializer):
    """Extended serializer with submission and validation info."""

    latest_validation = serializers.SerializerMethodField()

    class Meta(ClaimSerializer.Meta):
        fields = ClaimSerializer.Meta.fields + ["latest_validation", "submitted_at"]

    def get_latest_validation(self, obj):
        result = obj.validation_results.first()
        if not result:
            return None
        return {
            "is_valid": result.is_valid,
            "total_errors": result.total_errors,
            "total_warnings": result.total_warnings,
            "ran_at": result.ran_at,
        }
