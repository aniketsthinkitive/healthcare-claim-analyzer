from datetime import date

import factory
from factory.django import DjangoModelFactory

from claim_analyzer.constants import ClaimStatus, ClaimType
from claim_analyzer.models import Claim, ClaimLine


class ClaimFactory(DjangoModelFactory):
    class Meta:
        model = Claim

    patient_control_number = factory.Sequence(lambda n: f"PCN{n:08d}")
    status = ClaimStatus.DRAFT
    claim_type = ClaimType.PROFESSIONAL
    subscriber_id = factory.Faker("bothify", text="??#########")
    subscriber_first_name = factory.Faker("first_name")
    subscriber_last_name = factory.Faker("last_name")
    subscriber_dob = factory.LazyFunction(lambda: date(1980, 1, 15))
    subscriber_gender = "M"
    payer_id = "00431"
    billing_provider_npi = "1234567893"  # Valid Luhn NPI
    billing_provider_tax_id = "123456789"
    billing_provider_name = "Test Medical Group"
    total_charge_amount = factory.LazyFunction(lambda: 150.00)
    service_date_from = factory.LazyFunction(date.today)
    service_date_to = factory.LazyFunction(date.today)
    diagnosis_codes = factory.LazyFunction(
        lambda: [{"code": "M54.5", "description": "Low back pain"}]
    )


class ClaimLineFactory(DjangoModelFactory):
    class Meta:
        model = ClaimLine

    claim = factory.SubFactory(ClaimFactory)
    line_number = factory.Sequence(lambda n: n + 1)
    procedure_code = "99213"
    diagnosis_pointers = [1]
    charge_amount = factory.LazyFunction(lambda: 150.00)
    unit_count = 1
    service_date_from = factory.LazyFunction(date.today)


class ValidClaimFactory(ClaimFactory):
    """A claim that should pass all rule-based validators."""

    @factory.post_generation
    def with_lines(self, create, extracted, **kwargs):
        if create:
            ClaimLineFactory(claim=self, line_number=1)


class InvalidNPIClaimFactory(ClaimFactory):
    """A claim with an invalid NPI for testing."""

    billing_provider_npi = "1234567890"  # Fails Luhn check
