import hashlib
import logging

from django.db import transaction

from claim_analyzer.conf import app_settings
from claim_analyzer.constants import ClaimStatus
from claim_analyzer.models import Claim, ValidationFinding, ValidationResult
from claim_analyzer.validators.pipeline import PipelineResult, ValidationPipeline
from claim_analyzer.validators.registry import registry

logger = logging.getLogger(__name__)


class ValidationService:
    """Orchestrates claim validation using the configured pipeline."""

    def validate_claim(
        self,
        claim: Claim,
        include_ai: bool = True,
    ) -> PipelineResult:
        claim = Claim.objects.prefetch_related("lines").get(pk=claim.pk)

        rule_validators = registry.build_pipeline(app_settings.VALIDATION_PIPELINE)
        ai_validators = []
        if include_ai and app_settings.LLM_API_KEY:
            ai_validators = registry.build_pipeline(app_settings.AI_VALIDATION_PIPELINE)

        pipeline = ValidationPipeline(
            rule_validators=rule_validators,
            ai_validators=ai_validators,
            version=self._get_pipeline_version(),
        )

        claim.status = ClaimStatus.VALIDATING
        claim.save(update_fields=["status", "updated_at"])

        result = pipeline.run(claim)

        self._persist_result(claim, result)

        claim.status = (
            ClaimStatus.VALIDATED if result.is_valid else ClaimStatus.VALIDATION_FAILED
        )
        claim.save(update_fields=["status", "updated_at"])

        return result

    @transaction.atomic
    def _persist_result(self, claim: Claim, result: PipelineResult) -> ValidationResult:
        validation_result = ValidationResult.objects.create(
            claim=claim,
            is_valid=result.is_valid,
            pipeline_version=result.pipeline_version,
            total_errors=result.total_errors,
            total_warnings=result.total_warnings,
            duration_ms=result.duration_ms,
        )

        findings_to_create = []
        for output in result.outputs:
            for finding in output.findings:
                findings_to_create.append(
                    ValidationFinding(
                        validation_result=validation_result,
                        validator_name=output.validator_name,
                        validator_type=output.validator_type,
                        severity=finding.severity,
                        field_name=finding.field_name,
                        code=finding.code,
                        message=finding.message,
                        suggestion=finding.suggestion,
                        context=finding.context,
                        line_number=finding.line_number,
                    )
                )

        ValidationFinding.objects.bulk_create(findings_to_create)
        return validation_result

    def _get_pipeline_version(self) -> str:
        paths = app_settings.VALIDATION_PIPELINE + app_settings.AI_VALIDATION_PIPELINE
        content = "|".join(paths)
        return hashlib.sha256(content.encode()).hexdigest()[:12]
