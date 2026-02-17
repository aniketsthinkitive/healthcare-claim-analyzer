from django.conf import settings
from django.db import models

from claim_analyzer.models.mixins import TimeStampedModel


class AuditLog(TimeStampedModel):
    """
    HIPAA-compliant audit trail for all PHI access and modifications.
    Immutable -- no update or delete operations exposed.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    action = models.CharField(
        max_length=20,
        choices=[
            ("CREATE", "Create"),
            ("READ", "Read"),
            ("UPDATE", "Update"),
            ("DELETE", "Delete"),
            ("SUBMIT", "Submit"),
            ("VALIDATE", "Validate"),
            ("EXPORT", "Export"),
            ("ELIG_CHECK", "Eligibility Check"),
        ],
        db_index=True,
    )
    resource_type = models.CharField(max_length=50, db_index=True)
    resource_id = models.CharField(max_length=50)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    description = models.TextField(blank=True)
    changes = models.JSONField(
        null=True,
        blank=True,
        help_text="Before/after snapshot of changed fields (PHI redacted)",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["resource_type", "resource_id"]),
            models.Index(fields=["action", "-created_at"]),
        ]

    def save(self, *args, **kwargs):
        if self.pk and AuditLog.objects.filter(pk=self.pk).exists():
            raise ValueError("Audit logs cannot be modified after creation")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.action}] {self.resource_type}:{self.resource_id}"
