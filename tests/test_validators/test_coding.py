import pytest

from claim_analyzer.validators.rule_based.coding import CodingValidator
from tests.factories import ClaimFactory, ClaimLineFactory


@pytest.mark.django_db
class TestCodingValidator:
    def setup_method(self):
        self.validator = CodingValidator()

    def test_valid_codes_pass(self):
        claim = ClaimFactory(
            diagnosis_codes=[{"code": "M54.5", "description": "Low back pain"}]
        )
        ClaimLineFactory(
            claim=claim,
            line_number=1,
            procedure_code="99213",
            diagnosis_pointers=[1],
        )
        result = self.validator.validate(claim)
        assert result.passed is True

    def test_invalid_icd10_format(self):
        claim = ClaimFactory(
            diagnosis_codes=[{"code": "123.45", "description": "Invalid"}]
        )
        ClaimLineFactory(claim=claim, line_number=1, procedure_code="99213", diagnosis_pointers=[1])
        result = self.validator.validate(claim)
        assert result.passed is False
        assert any(f.code == "ICD10_FORMAT_INVALID" for f in result.findings)

    def test_no_diagnosis_codes(self):
        claim = ClaimFactory(diagnosis_codes=[])
        ClaimLineFactory(claim=claim, line_number=1, procedure_code="99213")
        result = self.validator.validate(claim)
        assert result.passed is False
        assert any(f.code == "NO_DIAGNOSIS_CODES" for f in result.findings)

    def test_diagnosis_pointer_out_of_range(self):
        claim = ClaimFactory(
            diagnosis_codes=[{"code": "M54.5", "description": "Low back pain"}]
        )
        ClaimLineFactory(
            claim=claim,
            line_number=1,
            procedure_code="99213",
            diagnosis_pointers=[1, 5],  # 5 is out of range
        )
        result = self.validator.validate(claim)
        assert result.passed is False
        assert any(f.code == "DIAGNOSIS_POINTER_OUT_OF_RANGE" for f in result.findings)

    def test_no_diagnosis_pointer(self):
        claim = ClaimFactory(
            diagnosis_codes=[{"code": "M54.5", "description": "Low back pain"}]
        )
        ClaimLineFactory(
            claim=claim,
            line_number=1,
            procedure_code="99213",
            diagnosis_pointers=[],
        )
        result = self.validator.validate(claim)
        assert result.passed is False
        assert any(f.code == "NO_DIAGNOSIS_POINTER" for f in result.findings)

    def test_hcpcs_code_valid(self):
        claim = ClaimFactory(
            diagnosis_codes=[{"code": "E11.9", "description": "Type 2 diabetes"}]
        )
        ClaimLineFactory(
            claim=claim,
            line_number=1,
            procedure_code="A4253",  # HCPCS
            diagnosis_pointers=[1],
        )
        result = self.validator.validate(claim)
        assert result.passed is True
