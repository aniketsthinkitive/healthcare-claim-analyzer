from django.db import models


class ClaimStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    VALIDATING = "validating", "Validating"
    VALIDATED = "validated", "Validated"
    VALIDATION_FAILED = "validation_failed", "Validation Failed"
    REVALIDATED = "revalidated", "Revalidated"
    SUBMITTING = "submitting", "Submitting"
    SUBMITTED = "submitted", "Submitted"
    ACKNOWLEDGED = "acknowledged", "Acknowledged"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"
    DENIED = "denied", "Denied"
    PAID = "paid", "Paid"
    APPEALING = "appealing", "Appealing"
    VOIDED = "voided", "Voided"


class ClaimType(models.TextChoices):
    PROFESSIONAL = "837P", "Professional (837P)"
    INSTITUTIONAL = "837I", "Institutional (837I)"


class RelationshipCode(models.TextChoices):
    SELF = "18", "Self"
    SPOUSE = "01", "Spouse"
    CHILD = "19", "Child"
    DEPENDENT = "G8", "Dependent"
    OTHER = "21", "Other"


class ValidationSeverity(models.TextChoices):
    ERROR = "error", "Error"
    WARNING = "warning", "Warning"
    INFO = "info", "Info"


class ValidatorType(models.TextChoices):
    RULE_BASED = "rule_based", "Rule-Based"
    AI_POWERED = "ai_powered", "AI-Powered"


class SubmissionStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SUBMITTING = "submitting", "Submitting"
    SUBMITTED = "submitted", "Submitted"
    PARTIAL_FAILURE = "partial_failure", "Partial Failure"
    FAILED = "failed", "Failed"


class RejectionCategory(models.TextChoices):
    DEMOGRAPHICS = "DEMOGRAPHICS", "Patient Demographics"
    ELIGIBILITY = "ELIGIBILITY", "Eligibility / Coverage"
    CODING = "CODING", "Coding Errors"
    AUTHORIZATION = "AUTHORIZATION", "Prior Authorization"
    DOCUMENTATION = "DOCUMENTATION", "Documentation"
    MONETARY = "MONETARY", "Monetary / Charges"
    DUPLICATE = "DUPLICATE", "Duplicate Claim"
    TIMELY_FILING = "TIMELY_FILING", "Timely Filing"
    PROVIDER = "PROVIDER", "Provider / NPI"
    OTHER = "OTHER", "Other"
