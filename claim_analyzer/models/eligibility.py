from django.db import models
from encrypted_model_fields.fields import EncryptedCharField

from claim_analyzer.models.mixins import TimeStampedModel


class EligibilityCheck(TimeStampedModel):
    """Records real-time eligibility verification requests and results."""

    claim = models.ForeignKey(
        "Claim",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="eligibility_checks",
    )

    # Request fields
    subscriber_id = EncryptedCharField(max_length=80)
    subscriber_first_name = EncryptedCharField(max_length=60)
    subscriber_last_name = EncryptedCharField(max_length=60)
    subscriber_dob = models.DateField()
    payer_id = models.CharField(max_length=20)
    provider_npi = models.CharField(max_length=10)
    service_date = models.DateField()

    # Result
    is_eligible = models.BooleanField(null=True)
    response_data = models.JSONField(null=True, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ["-checked_at"]

    def __str__(self):
        status = "eligible" if self.is_eligible else "ineligible" if self.is_eligible is False else "pending"
        return f"Eligibility {status} for {self.payer_id}"
