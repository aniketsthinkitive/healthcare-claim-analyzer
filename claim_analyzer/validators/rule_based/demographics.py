from datetime import date

from claim_analyzer.constants import RelationshipCode, ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class DemographicsValidator(BaseValidator):
    """Validates patient and subscriber demographic data."""

    name = "DemographicsValidator"
    validator_type = ValidatorType.RULE_BASED
    fail_fast = False

    def validate(self, claim) -> ValidatorOutput:
        findings = []

        # Subscriber DOB validation
        if claim.subscriber_dob:
            if claim.subscriber_dob > date.today():
                findings.append(
                    Finding(
                        code="SUBSCRIBER_DOB_FUTURE",
                        message="Subscriber date of birth is in the future",
                        severity=ValidationSeverity.ERROR,
                        field_name="subscriber_dob",
                    )
                )

            age = self._compute_age(claim.subscriber_dob)
            if age is not None and age > 130:
                findings.append(
                    Finding(
                        code="SUBSCRIBER_DOB_IMPLAUSIBLE",
                        message=f"Subscriber age ({age}) is implausibly high",
                        severity=ValidationSeverity.WARNING,
                        field_name="subscriber_dob",
                    )
                )

        # Gender validation
        if claim.subscriber_gender not in ("M", "F", "U"):
            findings.append(
                Finding(
                    code="SUBSCRIBER_GENDER_INVALID",
                    message=f"Subscriber gender '{claim.subscriber_gender}' is invalid (use M, F, or U)",
                    severity=ValidationSeverity.ERROR,
                    field_name="subscriber_gender",
                )
            )

        # If patient is not subscriber, validate patient fields
        if claim.patient_relationship != RelationshipCode.SELF:
            if not claim.patient_first_name or not claim.patient_last_name:
                findings.append(
                    Finding(
                        code="PATIENT_NAME_MISSING",
                        message="Patient name is required when patient is not the subscriber",
                        severity=ValidationSeverity.ERROR,
                        field_name="patient_first_name",
                    )
                )

            if not claim.patient_dob:
                findings.append(
                    Finding(
                        code="PATIENT_DOB_MISSING",
                        message="Patient DOB is required when patient is not the subscriber",
                        severity=ValidationSeverity.ERROR,
                        field_name="patient_dob",
                    )
                )

            if not claim.patient_gender:
                findings.append(
                    Finding(
                        code="PATIENT_GENDER_MISSING",
                        message="Patient gender is required when patient is not the subscriber",
                        severity=ValidationSeverity.ERROR,
                        field_name="patient_gender",
                    )
                )

        # Service date validation
        if claim.service_date_from and claim.service_date_to:
            if claim.service_date_from > claim.service_date_to:
                findings.append(
                    Finding(
                        code="SERVICE_DATE_RANGE_INVALID",
                        message="Service date from is after service date to",
                        severity=ValidationSeverity.ERROR,
                        field_name="service_date_from",
                    )
                )

            if claim.service_date_from > date.today():
                findings.append(
                    Finding(
                        code="SERVICE_DATE_FUTURE",
                        message="Service date is in the future",
                        severity=ValidationSeverity.WARNING,
                        field_name="service_date_from",
                    )
                )

        return self._make_output(findings)

    @staticmethod
    def _compute_age(dob: date) -> int | None:
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
