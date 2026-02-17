from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class SubscriberIDValidator(BaseValidator):
    """Validates subscriber/member ID format and presence."""

    name = "SubscriberIDValidator"
    validator_type = ValidatorType.RULE_BASED
    fail_fast = False

    def validate(self, claim) -> ValidatorOutput:
        findings = []
        sub_id = claim.subscriber_id or ""

        if not sub_id.strip():
            findings.append(
                Finding(
                    code="SUBSCRIBER_ID_MISSING",
                    message="Subscriber/Member ID is missing",
                    severity=ValidationSeverity.ERROR,
                    field_name="subscriber_id",
                )
            )
            return self._make_output(findings)

        # Check minimum length
        if len(sub_id.strip()) < 3:
            findings.append(
                Finding(
                    code="SUBSCRIBER_ID_TOO_SHORT",
                    message=f"Subscriber ID '{sub_id}' is too short (minimum 3 characters)",
                    severity=ValidationSeverity.ERROR,
                    field_name="subscriber_id",
                )
            )

        # Check for obviously invalid patterns
        if sub_id.strip().lower() in ("none", "n/a", "unknown", "test", "0", "00"):
            findings.append(
                Finding(
                    code="SUBSCRIBER_ID_PLACEHOLDER",
                    message=f"Subscriber ID '{sub_id}' appears to be a placeholder",
                    severity=ValidationSeverity.ERROR,
                    field_name="subscriber_id",
                )
            )

        # Check group number if present
        if claim.group_number:
            if len(claim.group_number.strip()) < 2:
                findings.append(
                    Finding(
                        code="GROUP_NUMBER_TOO_SHORT",
                        message="Group number is too short",
                        severity=ValidationSeverity.WARNING,
                        field_name="group_number",
                    )
                )

        return self._make_output(findings)
