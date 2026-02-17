from claim_analyzer.conf import app_settings
from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class CodeValidationAI(BaseValidator):
    """
    AI-powered validator that uses an LLM to detect
    diagnosis-procedure code mismatches and coding errors.
    """

    name = "CodeValidationAI"
    validator_type = ValidatorType.AI_POWERED
    fail_fast = False

    def validate(self, claim) -> ValidatorOutput:
        if not app_settings.LLM_API_KEY:
            return self._make_output([])

        from claim_analyzer.integrations.claude.deidentifier import ClaimDeidentifier
        from claim_analyzer.integrations.llm import get_llm_client
        from claim_analyzer.integrations.llm.healthcare_client import HealthcareLLMClient

        healthcare = HealthcareLLMClient(get_llm_client())
        deidentifier = ClaimDeidentifier()
        claim_data = deidentifier.deidentify(claim)

        result = healthcare.validate_coding(claim_data)

        findings = []
        for f in result.get("findings", []):
            confidence = f.get("confidence", 0)
            if confidence < 0.7:
                continue

            severity_map = {
                "error": ValidationSeverity.ERROR,
                "warning": ValidationSeverity.WARNING,
                "info": ValidationSeverity.INFO,
            }
            severity = severity_map.get(f.get("severity", "info"), ValidationSeverity.INFO)

            # Downgrade AI errors to warnings unless confidence is very high
            if severity == ValidationSeverity.ERROR and confidence < 0.9:
                severity = ValidationSeverity.WARNING

            findings.append(
                Finding(
                    code=f.get("code", "AI_CODING_FINDING"),
                    message=f.get("message", ""),
                    severity=severity,
                    suggestion=f.get("suggestion", ""),
                    line_number=f.get("line_number"),
                    context={
                        "confidence": confidence,
                        "ai_model": healthcare.model,
                        "ai_provider": healthcare.provider,
                    },
                )
            )

        return self._make_output(findings)
