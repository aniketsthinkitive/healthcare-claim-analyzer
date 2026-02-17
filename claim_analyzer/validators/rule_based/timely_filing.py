from datetime import date, timedelta

from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput

# Default filing deadlines by payer type (days from date of service)
# These are conservative defaults; actual deadlines vary by payer contract
DEFAULT_FILING_DEADLINE_DAYS = 365

PAYER_FILING_DEADLINES = {
    # Medicare
    "00882": 365,
    # Medicaid (varies by state, using common default)
    "TXMED": 95,
    "CAMED": 180,
    # Common commercial payers
    "00431": 90,  # Aetna
    "00060": 180,  # Cigna
    "00810": 180,  # UnitedHealthcare
    "SB580": 90,  # BlueCross BlueShield (varies)
}


class TimelyFilingValidator(BaseValidator):
    """Checks whether the claim is within the payer's filing deadline."""

    name = "TimelyFilingValidator"
    validator_type = ValidatorType.RULE_BASED

    def validate(self, claim) -> ValidatorOutput:
        findings = []

        if not claim.service_date_from:
            return self._make_output(findings)

        deadline_days = PAYER_FILING_DEADLINES.get(
            claim.payer_id, DEFAULT_FILING_DEADLINE_DAYS
        )
        deadline_date = claim.service_date_from + timedelta(days=deadline_days)
        today = date.today()
        days_remaining = (deadline_date - today).days

        if days_remaining < 0:
            findings.append(
                Finding(
                    code="FILING_DEADLINE_PASSED",
                    message=(
                        f"Filing deadline has passed. Service date: {claim.service_date_from}, "
                        f"deadline: {deadline_date} ({abs(days_remaining)} days ago)"
                    ),
                    severity=ValidationSeverity.ERROR,
                    field_name="service_date_from",
                    context={
                        "service_date": str(claim.service_date_from),
                        "deadline_date": str(deadline_date),
                        "deadline_days": deadline_days,
                        "payer_id": claim.payer_id,
                    },
                )
            )
        elif days_remaining <= 30:
            findings.append(
                Finding(
                    code="FILING_DEADLINE_APPROACHING",
                    message=(
                        f"Filing deadline approaching: {days_remaining} days remaining "
                        f"(deadline: {deadline_date})"
                    ),
                    severity=ValidationSeverity.WARNING,
                    field_name="service_date_from",
                    context={
                        "days_remaining": days_remaining,
                        "deadline_date": str(deadline_date),
                    },
                    suggestion="Submit this claim as soon as possible",
                )
            )

        return self._make_output(findings)
