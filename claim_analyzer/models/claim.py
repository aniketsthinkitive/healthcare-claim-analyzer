from django.db import models
from encrypted_model_fields.fields import EncryptedCharField

from claim_analyzer.constants import ClaimStatus, ClaimType, RelationshipCode
from claim_analyzer.models.mixins import TimeStampedModel


class Claim(TimeStampedModel):
    """
    Represents a healthcare claim ready for validation and submission.
    Fields map to CMS-1500 / 837P structure.
    PHI fields use EncryptedCharField for at-rest encryption.
    """

    # Identifiers
    patient_control_number = models.CharField(
        max_length=38,
        unique=True,
        db_index=True,
        help_text="Unique claim identifier from the originating system",
    )
    claimmd_id = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        db_index=True,
        help_text="ClaimMD-assigned claim identifier after submission",
    )
    remote_claim_id = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Payer-assigned claim ID (from response)",
    )

    # Status
    status = models.CharField(
        max_length=30,
        choices=ClaimStatus.choices,
        default=ClaimStatus.DRAFT,
        db_index=True,
    )
    claim_type = models.CharField(
        max_length=10,
        choices=ClaimType.choices,
        default=ClaimType.PROFESSIONAL,
    )

    # Subscriber / Patient (PHI - encrypted)
    subscriber_id = EncryptedCharField(max_length=80)
    subscriber_first_name = EncryptedCharField(max_length=60)
    subscriber_last_name = EncryptedCharField(max_length=60)
    subscriber_dob = models.DateField(help_text="Subscriber date of birth")
    subscriber_gender = models.CharField(
        max_length=1,
        choices=[("M", "Male"), ("F", "Female"), ("U", "Unknown")],
    )
    subscriber_address_line = EncryptedCharField(max_length=255, blank=True)
    subscriber_city = models.CharField(max_length=100, blank=True)
    subscriber_state = models.CharField(max_length=2, blank=True)
    subscriber_zip = models.CharField(max_length=10, blank=True)

    # Patient (if different from subscriber)
    patient_relationship = models.CharField(
        max_length=2,
        choices=RelationshipCode.choices,
        default=RelationshipCode.SELF,
    )
    patient_first_name = EncryptedCharField(max_length=60, blank=True)
    patient_last_name = EncryptedCharField(max_length=60, blank=True)
    patient_dob = models.DateField(null=True, blank=True)
    patient_gender = models.CharField(max_length=1, blank=True)

    # Payer
    payer_id = models.CharField(max_length=20, db_index=True)
    payer_name = models.CharField(max_length=200, blank=True)
    group_number = models.CharField(max_length=50, blank=True)

    # Provider
    billing_provider_npi = models.CharField(max_length=10, db_index=True)
    billing_provider_tax_id = models.CharField(max_length=10)
    billing_provider_name = models.CharField(max_length=200)
    billing_provider_taxonomy = models.CharField(max_length=10, blank=True)
    rendering_provider_npi = models.CharField(max_length=10, blank=True)

    # Claim-level financial
    total_charge_amount = models.DecimalField(max_digits=10, decimal_places=2)
    patient_paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Facility / Place of Service
    facility_code = models.CharField(max_length=2, default="11")
    frequency_code = models.CharField(max_length=1, default="1")

    # Authorization
    prior_auth_number = models.CharField(max_length=50, blank=True)
    referral_number = models.CharField(max_length=50, blank=True)

    # Dates
    service_date_from = models.DateField()
    service_date_to = models.DateField()
    admission_date = models.DateField(null=True, blank=True)

    # Diagnosis codes (up to 12 per CMS-1500)
    diagnosis_codes = models.JSONField(
        default=list,
        help_text='List of {"code": "M54.5", "description": "..."}',
    )

    # Submission tracking
    submitted_at = models.DateTimeField(null=True, blank=True)
    submission_batch = models.ForeignKey(
        "SubmissionBatch",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="claims",
    )

    # Source system (for multi-project reuse)
    source_system = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text="Identifier for which project/system created this claim",
    )

    # Metadata
    raw_data = models.JSONField(
        null=True,
        blank=True,
        help_text="Original claim data as received from source system",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["payer_id", "status"]),
            models.Index(fields=["billing_provider_npi", "status"]),
        ]

    def __str__(self):
        return f"Claim {self.patient_control_number} [{self.status}]"

    @property
    def is_submittable(self):
        return self.status in (ClaimStatus.VALIDATED, ClaimStatus.REVALIDATED)

    @property
    def line_total(self):
        return sum(line.charge_amount for line in self.lines.all())


class ClaimLine(TimeStampedModel):
    """Individual service line within a claim (Loop 2400 in 837P)."""

    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="lines")
    line_number = models.PositiveIntegerField()

    # Procedure
    procedure_code = models.CharField(max_length=10, help_text="CPT or HCPCS code")
    procedure_code_type = models.CharField(
        max_length=5,
        default="HC",
        help_text="HC=CPT/HCPCS, ZZ=mutually defined",
    )
    modifier_1 = models.CharField(max_length=2, blank=True)
    modifier_2 = models.CharField(max_length=2, blank=True)
    modifier_3 = models.CharField(max_length=2, blank=True)
    modifier_4 = models.CharField(max_length=2, blank=True)

    # Diagnosis pointers (indices into claim.diagnosis_codes)
    diagnosis_pointers = models.JSONField(
        default=list,
        help_text="List of 1-based indices into claim.diagnosis_codes, e.g. [1, 2]",
    )

    # Financial
    charge_amount = models.DecimalField(max_digits=10, decimal_places=2)
    unit_count = models.DecimalField(max_digits=7, decimal_places=2, default=1)
    unit_type = models.CharField(max_length=2, default="UN")

    # Service dates
    service_date_from = models.DateField()
    service_date_to = models.DateField(null=True, blank=True)

    # Place of service
    place_of_service = models.CharField(max_length=2, default="11")

    # Revenue code (for institutional claims)
    revenue_code = models.CharField(max_length=4, blank=True)

    # NDC (drug)
    ndc_code = models.CharField(max_length=11, blank=True)

    # Rendering provider (if different from claim-level)
    rendering_provider_npi = models.CharField(max_length=10, blank=True)

    class Meta:
        ordering = ["line_number"]
        unique_together = [("claim", "line_number")]

    def __str__(self):
        return f"Line {self.line_number}: {self.procedure_code}"
