from django.db import models

from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.models.mixins import TimeStampedModel


class ValidationResult(TimeStampedModel):
    """Stores the outcome of running the validation pipeline on a claim."""

    claim = models.ForeignKey(
        "Claim", on_delete=models.CASCADE, related_name="validation_results"
    )
    is_valid = models.BooleanField(default=False)
    ran_at = models.DateTimeField(auto_now_add=True)
    pipeline_version = models.CharField(max_length=50)
    total_errors = models.PositiveIntegerField(default=0)
    total_warnings = models.PositiveIntegerField(default=0)
    duration_ms = models.PositiveIntegerField(
        help_text="Total pipeline execution time in milliseconds"
    )

    class Meta:
        ordering = ["-ran_at"]
        indexes = [
            models.Index(fields=["claim", "-ran_at"]),
        ]

    def __str__(self):
        status = "PASS" if self.is_valid else "FAIL"
        return f"Validation {status} for {self.claim_id} ({self.total_errors} errors)"


class ValidationFinding(TimeStampedModel):
    """Individual finding from a validator within the pipeline."""

    validation_result = models.ForeignKey(
        ValidationResult, on_delete=models.CASCADE, related_name="findings"
    )
    validator_name = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Name of the validator class that produced this finding",
    )
    validator_type = models.CharField(
        max_length=20,
        choices=ValidatorType.choices,
    )
    severity = models.CharField(
        max_length=10,
        choices=ValidationSeverity.choices,
    )
    field_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="The specific field that failed validation, if applicable",
    )
    code = models.CharField(
        max_length=50,
        help_text="Machine-readable error code, e.g. NPI_CHECKDIGIT_FAIL",
    )
    message = models.TextField(help_text="Human-readable description of the issue")
    suggestion = models.TextField(
        blank=True, help_text="Suggestion for remediation"
    )
    context = models.JSONField(
        default=dict,
        help_text="Additional structured context (e.g., expected vs actual values)",
    )
    line_number = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Claim line number if finding is line-specific",
    )

    class Meta:
        ordering = ["severity", "validator_name"]

    def __str__(self):
        return f"[{self.severity}] {self.code}: {self.message[:80]}"
