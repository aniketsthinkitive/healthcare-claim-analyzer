from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from claim_analyzer.constants import ValidationSeverity, ValidatorType


@dataclass
class Finding:
    """A single validation finding."""

    code: str
    message: str
    severity: ValidationSeverity
    field_name: str = ""
    line_number: Optional[int] = None
    suggestion: str = ""
    context: dict = field(default_factory=dict)


@dataclass
class ValidatorOutput:
    """Output from a single validator."""

    validator_name: str
    validator_type: ValidatorType
    findings: list[Finding] = field(default_factory=list)
    passed: bool = True
    duration_ms: int = 0

    @property
    def errors(self):
        return [f for f in self.findings if f.severity == ValidationSeverity.ERROR]

    @property
    def warnings(self):
        return [f for f in self.findings if f.severity == ValidationSeverity.WARNING]


class BaseValidator(ABC):
    """
    Abstract base class for all validators.

    Validators are stateless. They receive a Claim instance and
    return a ValidatorOutput. They MUST NOT modify the claim.
    """

    name: str = ""
    validator_type: ValidatorType = ValidatorType.RULE_BASED
    fail_fast: bool = False

    @abstractmethod
    def validate(self, claim) -> ValidatorOutput:
        """
        Validate the claim and return findings.

        Args:
            claim: A Claim model instance with prefetched lines.

        Returns:
            ValidatorOutput with any findings.
        """
        ...

    def _make_output(self, findings: list[Finding]) -> ValidatorOutput:
        has_errors = any(f.severity == ValidationSeverity.ERROR for f in findings)
        return ValidatorOutput(
            validator_name=self.name or self.__class__.__name__,
            validator_type=self.validator_type,
            findings=findings,
            passed=not has_errors,
        )
