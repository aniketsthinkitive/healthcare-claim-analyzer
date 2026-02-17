from django.db import models

from claim_analyzer.models.mixins import TimeStampedModel


class RejectionHistory(TimeStampedModel):
    """Records payer rejections/denials received from ClaimMD responses."""

    claim = models.ForeignKey(
        "Claim", on_delete=models.CASCADE, related_name="rejections"
    )
    rejection_code = models.CharField(max_length=20, db_index=True)
    rejection_reason = models.TextField()
    rejection_category = models.CharField(
        max_length=50,
        db_index=True,
        help_text="Categorized: DEMOGRAPHICS, CODING, AUTH, ELIGIBILITY, etc.",
    )
    payer_id = models.CharField(max_length=20, db_index=True)
    received_at = models.DateTimeField()
    raw_response = models.JSONField(null=True, blank=True)

    # Fields for learning/pattern detection
    was_preventable = models.BooleanField(
        null=True,
        help_text="Set by analytics: would our validators have caught this?",
    )
    matched_pattern = models.ForeignKey(
        "RejectionPattern",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="instances",
    )

    class Meta:
        ordering = ["-received_at"]
        indexes = [
            models.Index(fields=["rejection_category", "payer_id"]),
            models.Index(fields=["rejection_code", "-received_at"]),
        ]

    def __str__(self):
        return f"Rejection {self.rejection_code} on {self.claim_id}"


class RejectionPattern(TimeStampedModel):
    """
    Learned patterns from rejection history.
    Used by analytics to identify systemic issues and
    improve validator rules over time.
    """

    name = models.CharField(max_length=200)
    description = models.TextField()
    rejection_code = models.CharField(max_length=20, db_index=True)
    payer_id = models.CharField(
        max_length=20,
        blank=True,
        help_text="If blank, pattern applies across all payers",
    )
    frequency = models.PositiveIntegerField(default=0)
    first_seen = models.DateTimeField()
    last_seen = models.DateTimeField()
    suggested_validator = models.CharField(
        max_length=200,
        blank=True,
        help_text="Validator class that should catch this, if identified",
    )
    auto_generated = models.BooleanField(
        default=False,
        help_text="True if pattern was identified by AI analytics",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-frequency"]

    def __str__(self):
        return f"Pattern: {self.name} ({self.frequency}x)"
