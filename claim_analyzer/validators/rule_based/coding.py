import re

from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput

# ICD-10-CM: letter (not U) + digit + digit + optional (. + up to 4 alphanum)
ICD10_CM_PATTERN = re.compile(r"^[A-TV-Z]\d{2}(\.\d{1,4})?$", re.IGNORECASE)

# CPT: 5 digits or 4 digits + letter
CPT_PATTERN = re.compile(r"^\d{4}[0-9A-Z]$")

# HCPCS Level II: letter + 4 digits
HCPCS_PATTERN = re.compile(r"^[A-V]\d{4}$", re.IGNORECASE)


class CodingValidator(BaseValidator):
    """
    Validates ICD-10, CPT, and HCPCS codes for format correctness.
    Also checks diagnosis pointer integrity.
    """

    name = "CodingValidator"
    validator_type = ValidatorType.RULE_BASED

    def validate(self, claim) -> ValidatorOutput:
        findings = []

        dx_codes = claim.diagnosis_codes or []
        if not dx_codes:
            findings.append(
                Finding(
                    code="NO_DIAGNOSIS_CODES",
                    message="Claim has no diagnosis codes",
                    severity=ValidationSeverity.ERROR,
                    field_name="diagnosis_codes",
                )
            )
        else:
            for i, dx in enumerate(dx_codes):
                code = dx.get("code", "") if isinstance(dx, dict) else dx
                if not ICD10_CM_PATTERN.match(code):
                    findings.append(
                        Finding(
                            code="ICD10_FORMAT_INVALID",
                            message=f"Diagnosis code '{code}' does not match ICD-10-CM format",
                            severity=ValidationSeverity.ERROR,
                            field_name=f"diagnosis_codes[{i}]",
                            context={
                                "code": code,
                                "expected_pattern": "Letter + 2 digits [.1-4 chars]",
                            },
                        )
                    )

        for line in claim.lines.all():
            findings.extend(self._validate_line(line, len(dx_codes)))

        return self._make_output(findings)

    def _validate_line(self, line, dx_count: int) -> list[Finding]:
        findings = []

        code = line.procedure_code
        if not (CPT_PATTERN.match(code) or HCPCS_PATTERN.match(code)):
            findings.append(
                Finding(
                    code="PROCEDURE_CODE_FORMAT_INVALID",
                    message=f"Procedure code '{code}' does not match CPT or HCPCS format",
                    severity=ValidationSeverity.ERROR,
                    field_name="procedure_code",
                    line_number=line.line_number,
                )
            )

        pointers = line.diagnosis_pointers or []
        if not pointers:
            findings.append(
                Finding(
                    code="NO_DIAGNOSIS_POINTER",
                    message=f"Service line {line.line_number} has no diagnosis pointers",
                    severity=ValidationSeverity.ERROR,
                    field_name="diagnosis_pointers",
                    line_number=line.line_number,
                )
            )
        else:
            for ptr in pointers:
                if ptr < 1 or ptr > dx_count:
                    findings.append(
                        Finding(
                            code="DIAGNOSIS_POINTER_OUT_OF_RANGE",
                            message=(
                                f"Line {line.line_number}: diagnosis pointer {ptr} "
                                f"references nonexistent diagnosis (claim has {dx_count})"
                            ),
                            severity=ValidationSeverity.ERROR,
                            field_name="diagnosis_pointers",
                            line_number=line.line_number,
                            context={"pointer": ptr, "dx_count": dx_count},
                        )
                    )

        return findings
