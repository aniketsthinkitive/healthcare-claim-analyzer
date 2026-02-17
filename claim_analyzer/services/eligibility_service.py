import logging
from datetime import datetime, timezone

from claim_analyzer.conf import app_settings
from claim_analyzer.exceptions import APIKeyMissingError
from claim_analyzer.models import Claim, EligibilityCheck

logger = logging.getLogger(__name__)


class EligibilityService:
    """Orchestrates eligibility verification via ClaimMD."""

    def __init__(self, client=None):
        self._client = client

    @property
    def client(self):
        if self._client is None:
            if not app_settings.CLAIMMD_ACCOUNT_KEY:
                raise APIKeyMissingError(
                    "CLAIMMD_ACCOUNT_KEY is required for eligibility checks. "
                    "Set it in your .env file."
                )
            from claim_analyzer.integrations.claimmd.client import ClaimMDClient

            self._client = ClaimMDClient()
        return self._client

    def check_for_claim(self, claim: Claim) -> EligibilityCheck:
        check = EligibilityCheck.objects.create(
            claim=claim,
            subscriber_id=claim.subscriber_id,
            subscriber_first_name=claim.subscriber_first_name,
            subscriber_last_name=claim.subscriber_last_name,
            subscriber_dob=claim.subscriber_dob,
            payer_id=claim.payer_id,
            provider_npi=claim.billing_provider_npi,
            service_date=claim.service_date_from,
        )

        try:
            params = {
                "insLastName": claim.subscriber_last_name,
                "insFirstName": claim.subscriber_first_name,
                "insDOB": claim.subscriber_dob.strftime("%Y%m%d"),
                "payerid": claim.payer_id,
                "provNPI": claim.billing_provider_npi,
                "provTaxID": claim.billing_provider_tax_id,
                "serviceDate": claim.service_date_from.strftime("%Y%m%d"),
                "insNum": claim.subscriber_id,
            }

            result = self.client.check_eligibility(params)

            check.is_eligible = result.get("eligible", None)
            check.response_data = result
            check.checked_at = datetime.now(timezone.utc)
            check.save()

        except Exception as exc:
            logger.exception("Eligibility check failed for claim %s", claim.pk)
            check.error_message = str(exc)
            check.save()

        return check
