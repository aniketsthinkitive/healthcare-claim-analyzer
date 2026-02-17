import logging
import time
from dataclasses import dataclass, field

from claim_analyzer.constants import ValidationSeverity
from claim_analyzer.validators.base import BaseValidator, Finding, ValidatorOutput

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Aggregated result from running the full validation pipeline."""

    is_valid: bool = True
    outputs: list[ValidatorOutput] = field(default_factory=list)
    total_errors: int = 0
    total_warnings: int = 0
    duration_ms: int = 0
    pipeline_version: str = ""

    @property
    def all_findings(self):
        findings = []
        for output in self.outputs:
            findings.extend(output.findings)
        return findings

    @property
    def errors(self):
        return [f for o in self.outputs for f in o.errors]

    @property
    def warnings(self):
        return [f for o in self.outputs for f in o.warnings]


class ValidationPipeline:
    """
    Executes an ordered sequence of validators against a claim.

    Rule-based validators run first; AI validators run second
    and only if rule-based validators pass (configurable).
    """

    def __init__(
        self,
        rule_validators: list[BaseValidator],
        ai_validators: list[BaseValidator] | None = None,
        skip_ai_on_rule_failure: bool = True,
        version: str = "1.0",
    ):
        self.rule_validators = rule_validators
        self.ai_validators = ai_validators or []
        self.skip_ai_on_rule_failure = skip_ai_on_rule_failure
        self.version = version

    def run(self, claim) -> PipelineResult:
        start = time.monotonic()
        result = PipelineResult(pipeline_version=self.version)

        # Phase 1: Rule-based validators
        rule_failed = False
        for validator in self.rule_validators:
            output = self._run_one(validator, claim)
            result.outputs.append(output)
            if not output.passed:
                rule_failed = True
                if validator.fail_fast:
                    logger.info("Pipeline halted: fail-fast on %s", validator.name)
                    break

        # Phase 2: AI validators (optional)
        if self.ai_validators and not (self.skip_ai_on_rule_failure and rule_failed):
            for validator in self.ai_validators:
                output = self._run_one(validator, claim)
                result.outputs.append(output)

        # Aggregate
        result.total_errors = len(result.errors)
        result.total_warnings = len(result.warnings)
        result.is_valid = result.total_errors == 0
        result.duration_ms = int((time.monotonic() - start) * 1000)
        return result

    def _run_one(self, validator: BaseValidator, claim) -> ValidatorOutput:
        start = time.monotonic()
        try:
            output = validator.validate(claim)
        except Exception as exc:
            logger.exception("Validator %s raised exception", validator.name)
            output = ValidatorOutput(
                validator_name=validator.name or validator.__class__.__name__,
                validator_type=validator.validator_type,
                findings=[
                    Finding(
                        code="VALIDATOR_ERROR",
                        message=f"Validator {validator.name} failed: {exc}",
                        severity=ValidationSeverity.ERROR,
                    )
                ],
                passed=False,
            )
        output.duration_ms = int((time.monotonic() - start) * 1000)
        return output
