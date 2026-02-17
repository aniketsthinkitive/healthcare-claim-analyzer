from decimal import Decimal

from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class MonetaryValidator(BaseValidator):
    """Validates charge amounts, balance checks, and monetary integrity."""

    name = "MonetaryValidator"
    validator_type = ValidatorType.RULE_BASED

    def validate(self, claim) -> ValidatorOutput:
        findings = []

        # Total charge must be positive
        if claim.total_charge_amount <= 0:
            findings.append(
                Finding(
                    code="TOTAL_CHARGE_NOT_POSITIVE",
                    message=f"Total charge amount ({claim.total_charge_amount}) must be positive",
                    severity=ValidationSeverity.ERROR,
                    field_name="total_charge_amount",
                )
            )

        # Check individual line amounts
        lines = list(claim.lines.all())
        line_total = Decimal("0")
        for line in lines:
            if line.charge_amount < 0:
                findings.append(
                    Finding(
                        code="LINE_CHARGE_NEGATIVE",
                        message=f"Line {line.line_number}: charge amount ({line.charge_amount}) is negative",
                        severity=ValidationSeverity.ERROR,
                        field_name="charge_amount",
                        line_number=line.line_number,
                    )
                )

            if line.unit_count <= 0:
                findings.append(
                    Finding(
                        code="LINE_UNITS_NOT_POSITIVE",
                        message=f"Line {line.line_number}: unit count ({line.unit_count}) must be positive",
                        severity=ValidationSeverity.ERROR,
                        field_name="unit_count",
                        line_number=line.line_number,
                    )
                )

            line_total += line.charge_amount

        # Balance check: total charge should equal sum of line charges
        if lines and line_total != claim.total_charge_amount:
            findings.append(
                Finding(
                    code="CHARGE_BALANCE_MISMATCH",
                    message=(
                        f"Total charge ({claim.total_charge_amount}) does not equal "
                        f"sum of line charges ({line_total})"
                    ),
                    severity=ValidationSeverity.ERROR,
                    field_name="total_charge_amount",
                    context={
                        "total_charge": str(claim.total_charge_amount),
                        "line_total": str(line_total),
                        "difference": str(claim.total_charge_amount - line_total),
                    },
                )
            )

        # Patient paid should not exceed total charge
        if claim.patient_paid_amount > claim.total_charge_amount:
            findings.append(
                Finding(
                    code="PATIENT_PAID_EXCEEDS_TOTAL",
                    message="Patient paid amount exceeds total charge amount",
                    severity=ValidationSeverity.WARNING,
                    field_name="patient_paid_amount",
                )
            )

        return self._make_output(findings)
