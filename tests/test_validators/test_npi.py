import pytest

from claim_analyzer.validators.rule_based.npi import NPIValidator
from tests.factories import ClaimFactory, ClaimLineFactory


@pytest.mark.django_db
class TestNPIValidator:
    def setup_method(self):
        self.validator = NPIValidator()

    def test_valid_npi_passes(self):
        claim = ClaimFactory(billing_provider_npi="1234567893")
        ClaimLineFactory(claim=claim, line_number=1)
        result = self.validator.validate(claim)
        assert result.passed is True
        assert len(result.findings) == 0

    def test_invalid_checkdigit_fails(self):
        claim = ClaimFactory(billing_provider_npi="1234567890")
        ClaimLineFactory(claim=claim, line_number=1)
        result = self.validator.validate(claim)
        assert result.passed is False
        assert any(f.code == "NPI_CHECKDIGIT_FAIL" for f in result.findings)

    def test_short_npi_fails(self):
        claim = ClaimFactory(billing_provider_npi="12345")
        ClaimLineFactory(claim=claim, line_number=1)
        result = self.validator.validate(claim)
        assert result.passed is False
        assert any(f.code == "NPI_FORMAT_INVALID" for f in result.findings)

    def test_non_numeric_npi_fails(self):
        claim = ClaimFactory(billing_provider_npi="123456789A")
        ClaimLineFactory(claim=claim, line_number=1)
        result = self.validator.validate(claim)
        assert result.passed is False

    def test_empty_rendering_npi_skipped(self):
        claim = ClaimFactory(
            billing_provider_npi="1234567893",
            rendering_provider_npi="",
        )
        ClaimLineFactory(claim=claim, line_number=1)
        result = self.validator.validate(claim)
        assert result.passed is True
