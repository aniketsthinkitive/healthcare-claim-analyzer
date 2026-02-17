from claim_analyzer.conf import app_settings
from claim_analyzer.constants import ValidationSeverity, ValidatorType
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput


class PriorAuthAI(BaseValidator):
    """AI-powered validator that checks prior authorization requirements."""

    name = "PriorAuthAI"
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

        result = healthcare.assess_prior_auth(claim_data, claim.payer_id)

        findings = []
        auth_required = result.get("auth_required", False)
        confidence = result.get("confidence", 0)

        if auth_required and confidence >= 0.7 and not claim.prior_auth_number:
            severity = (
                ValidationSeverity.ERROR
                if confidence >= 0.9
                else ValidationSeverity.WARNING
            )
            findings.append(
                Finding(
                    code="PRIOR_AUTH_LIKELY_REQUIRED",
                    message=(
                        "Prior authorization appears to be required "
                        "but none is on file"
                    ),
                    severity=severity,
                    field_name="prior_auth_number",
                    suggestion=result.get(
                        "summary", "Obtain prior authorization before submitting"
                    ),
                    context={
                        "confidence": confidence,
                        "ai_model": healthcare.model,
                        "ai_provider": healthcare.provider,
                    },
                )
            )

        for f in result.get("findings", []):
            f_confidence = f.get("confidence", 0)
            if f_confidence < 0.7:
                continue

            severity_map = {
                "error": ValidationSeverity.ERROR,
                "warning": ValidationSeverity.WARNING,
                "info": ValidationSeverity.INFO,
            }
            severity = severity_map.get(f.get("severity", "info"), ValidationSeverity.INFO)

            if severity == ValidationSeverity.ERROR and f_confidence < 0.9:
                severity = ValidationSeverity.WARNING

            findings.append(
                Finding(
                    code=f.get("code", "AI_PRIOR_AUTH_FINDING"),
                    message=f.get("message", ""),
                    severity=severity,
                    suggestion=f.get("suggestion", ""),
                    line_number=f.get("line_number"),
                    context={
                        "confidence": f_confidence,
                        "ai_model": healthcare.model,
                        "ai_provider": healthcare.provider,
                    },
                )
            )

        return self._make_output(findings)
