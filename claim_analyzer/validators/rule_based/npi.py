from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class NPIValidator(BaseValidator):
    """
    Validates NPI numbers using the Luhn check-digit algorithm.
    The check digit is computed by prepending '80840' to the first 9 digits,
    then applying Luhn-10. The 10th digit must satisfy the checksum.
    """

    name = "NPIValidator"
    validator_type = ValidatorType.RULE_BASED
    fail_fast = False

    def validate(self, claim) -> ValidatorOutput:
        findings = []

        findings.extend(
            self._check_npi(claim.billing_provider_npi, "billing_provider_npi")
        )

        if claim.rendering_provider_npi:
            findings.extend(
                self._check_npi(claim.rendering_provider_npi, "rendering_provider_npi")
            )

        for line in claim.lines.all():
            if line.rendering_provider_npi:
                findings.extend(
                    self._check_npi(
                        line.rendering_provider_npi,
                        "rendering_provider_npi",
                        line_number=line.line_number,
                    )
                )

        return self._make_output(findings)

    def _check_npi(
        self, npi: str, field_name: str, line_number: int | None = None
    ) -> list[Finding]:
        findings = []

        if not npi or len(npi) != 10 or not npi.isdigit():
            findings.append(
                Finding(
                    code="NPI_FORMAT_INVALID",
                    message=f"NPI '{npi}' must be exactly 10 digits",
                    severity=ValidationSeverity.ERROR,
                    field_name=field_name,
                    line_number=line_number,
                )
            )
            return findings

        prefixed = "80840" + npi
        if not self._luhn_check(prefixed):
            findings.append(
                Finding(
                    code="NPI_CHECKDIGIT_FAIL",
                    message=f"NPI '{npi}' fails Luhn check-digit validation",
                    severity=ValidationSeverity.ERROR,
                    field_name=field_name,
                    line_number=line_number,
                    suggestion="Verify the NPI at https://npiregistry.cms.hhs.gov/",
                )
            )

        return findings

    @staticmethod
    def _luhn_check(number_str: str) -> bool:
        digits = [int(d) for d in number_str]
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        total = sum(odd_digits)
        for d in even_digits:
            total += sum(divmod(d * 2, 10))
        return total % 10 == 0
