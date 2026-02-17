from django.contrib import admin

from claim_analyzer.models import (
    AuditLog,
    Claim,
    ClaimLine,
    EligibilityCheck,
    RejectionHistory,
    RejectionPattern,
    SubmissionBatch,
    ValidationFinding,
    ValidationResult,
)


class ClaimLineInline(admin.TabularInline):
    model = ClaimLine
    extra = 0
    fields = [
        "line_number",
        "procedure_code",
        "charge_amount",
        "unit_count",
        "diagnosis_pointers",
        "service_date_from",
    ]


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = [
        "patient_control_number",
        "status",
        "claim_type",
        "payer_id",
        "total_charge_amount",
        "service_date_from",
        "created_at",
    ]
    list_filter = ["status", "claim_type", "payer_id", "source_system"]
    search_fields = ["patient_control_number", "claimmd_id", "billing_provider_npi"]
    readonly_fields = ["id", "created_at", "updated_at"]
    inlines = [ClaimLineInline]


class ValidationFindingInline(admin.TabularInline):
    model = ValidationFinding
    extra = 0
    readonly_fields = [
        "validator_name",
        "severity",
        "code",
        "message",
        "field_name",
        "line_number",
    ]


@admin.register(ValidationResult)
class ValidationResultAdmin(admin.ModelAdmin):
    list_display = ["claim", "is_valid", "total_errors", "total_warnings", "ran_at"]
    list_filter = ["is_valid"]
    readonly_fields = ["id", "created_at"]
    inlines = [ValidationFindingInline]


@admin.register(RejectionHistory)
class RejectionHistoryAdmin(admin.ModelAdmin):
    list_display = [
        "claim",
        "rejection_code",
        "rejection_category",
        "payer_id",
        "was_preventable",
        "received_at",
    ]
    list_filter = ["rejection_category", "payer_id", "was_preventable"]
    search_fields = ["rejection_code", "rejection_reason"]


@admin.register(RejectionPattern)
class RejectionPatternAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "rejection_code",
        "payer_id",
        "frequency",
        "is_active",
        "auto_generated",
    ]
    list_filter = ["is_active", "auto_generated", "payer_id"]


@admin.register(SubmissionBatch)
class SubmissionBatchAdmin(admin.ModelAdmin):
    list_display = ["id", "status", "claim_count", "submitted_at"]
    list_filter = ["status"]


@admin.register(EligibilityCheck)
class EligibilityCheckAdmin(admin.ModelAdmin):
    list_display = ["claim", "payer_id", "is_eligible", "checked_at"]
    list_filter = ["is_eligible", "payer_id"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["action", "resource_type", "resource_id", "user", "created_at"]
    list_filter = ["action", "resource_type"]
    search_fields = ["resource_id", "description"]
    readonly_fields = [
        "id",
        "user",
        "action",
        "resource_type",
        "resource_id",
        "ip_address",
        "user_agent",
        "description",
        "changes",
        "created_at",
    ]

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
