from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput

REQUIRED_CLAIM_FIELDS = [
    ("patient_control_number", "Patient Control Number"),
    ("subscriber_id", "Subscriber/Member ID"),
    ("subscriber_first_name", "Subscriber First Name"),
    ("subscriber_last_name", "Subscriber Last Name"),
    ("subscriber_dob", "Subscriber Date of Birth"),
    ("subscriber_gender", "Subscriber Gender"),
    ("payer_id", "Payer ID"),
    ("billing_provider_npi", "Billing Provider NPI"),
    ("billing_provider_tax_id", "Billing Provider Tax ID"),
    ("billing_provider_name", "Billing Provider Name"),
    ("total_charge_amount", "Total Charge Amount"),
    ("service_date_from", "Service Date From"),
    ("service_date_to", "Service Date To"),
]

REQUIRED_LINE_FIELDS = [
    ("procedure_code", "Procedure Code"),
    ("charge_amount", "Charge Amount"),
    ("service_date_from", "Service Date From"),
]


class CompletenessValidator(BaseValidator):
    """Validates that all required fields are present and non-empty."""

    name = "CompletenessValidator"
    validator_type = ValidatorType.RULE_BASED
    fail_fast = True

    def validate(self, claim) -> ValidatorOutput:
        findings = []

        # Check required claim-level fields
        for field_name, label in REQUIRED_CLAIM_FIELDS:
            value = getattr(claim, field_name, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                findings.append(
                    Finding(
                        code="REQUIRED_FIELD_MISSING",
                        message=f"Required field '{label}' is missing or empty",
                        severity=ValidationSeverity.ERROR,
                        field_name=field_name,
                    )
                )

        # Must have at least one diagnosis code
        if not claim.diagnosis_codes:
            findings.append(
                Finding(
                    code="NO_DIAGNOSIS_CODES",
                    message="Claim must have at least one diagnosis code",
                    severity=ValidationSeverity.ERROR,
                    field_name="diagnosis_codes",
                )
            )

        # Must have at least one service line
        lines = list(claim.lines.all())
        if not lines:
            findings.append(
                Finding(
                    code="NO_SERVICE_LINES",
                    message="Claim must have at least one service line",
                    severity=ValidationSeverity.ERROR,
                    field_name="lines",
                )
            )
        else:
            for line in lines:
                for field_name, label in REQUIRED_LINE_FIELDS:
                    value = getattr(line, field_name, None)
                    if value is None or (isinstance(value, str) and not value.strip()):
                        findings.append(
                            Finding(
                                code="REQUIRED_LINE_FIELD_MISSING",
                                message=f"Line {line.line_number}: required field '{label}' is missing",
                                severity=ValidationSeverity.ERROR,
                                field_name=field_name,
                                line_number=line.line_number,
                            )
                        )

        return self._make_output(findings)
