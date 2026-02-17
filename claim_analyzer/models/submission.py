from django.db import models

from claim_analyzer.constants import SubmissionStatus
from claim_analyzer.models.mixins import TimeStampedModel


class SubmissionBatch(TimeStampedModel):
    """Groups claims submitted together in a single API call to ClaimMD."""

    status = models.CharField(
        max_length=20,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.PENDING,
    )
    claim_count = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(null=True, blank=True)
    claimmd_batch_id = models.CharField(max_length=100, blank=True)
    response_data = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    # Track last polled response ID for incremental polling
    last_response_id = models.CharField(
        max_length=50,
        default="0",
        help_text="ClaimMD last_responseid for incremental polling",
    )

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"Batch {self.id} [{self.status}] ({self.claim_count} claims)"
