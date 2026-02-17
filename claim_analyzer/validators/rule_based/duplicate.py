from claim_analyzer.constants import ClaimStatus, ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class DuplicateValidator(BaseValidator):
    """Detects potential duplicate claims based on patient + service + date."""

    name = "DuplicateValidator"
    validator_type = ValidatorType.RULE_BASED

    # Statuses that indicate a claim is already in the pipeline
    ACTIVE_STATUSES = [
        ClaimStatus.VALIDATED,
        ClaimStatus.SUBMITTING,
        ClaimStatus.SUBMITTED,
        ClaimStatus.ACKNOWLEDGED,
        ClaimStatus.ACCEPTED,
        ClaimStatus.PAID,
    ]

    def validate(self, claim) -> ValidatorOutput:
        from claim_analyzer.models import Claim

        findings = []

        # Look for existing claims with same subscriber + service date + payer
        duplicates = (
            Claim.objects.filter(
                subscriber_id=claim.subscriber_id,
                service_date_from=claim.service_date_from,
                payer_id=claim.payer_id,
                status__in=self.ACTIVE_STATUSES,
            )
            .exclude(pk=claim.pk)
            .values_list("patient_control_number", "status")[:5]
        )

        for pcn, status in duplicates:
            findings.append(
                Finding(
                    code="POTENTIAL_DUPLICATE",
                    message=(
                        f"Potential duplicate: claim {pcn} (status: {status}) "
                        f"has same subscriber, service date, and payer"
                    ),
                    severity=ValidationSeverity.WARNING,
                    field_name="patient_control_number",
                    context={"duplicate_pcn": pcn, "duplicate_status": status},
                    suggestion="Verify this is not a duplicate before submitting",
                )
            )

        return self._make_output(findings)
