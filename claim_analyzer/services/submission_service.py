import logging
from datetime import datetime, timezone

from django.db import transaction

from claim_analyzer.conf import app_settings
from claim_analyzer.constants import ClaimStatus, RejectionCategory, SubmissionStatus
from claim_analyzer.exceptions import APIKeyMissingError, ClaimNotSubmittableError
from claim_analyzer.models import Claim, RejectionHistory, SubmissionBatch

logger = logging.getLogger(__name__)


class SubmissionService:
    """Orchestrates claim submission to ClaimMD."""

    def __init__(self, client=None):
        self._client = client

    @property
    def client(self):
        if self._client is None:
            if not app_settings.CLAIMMD_ACCOUNT_KEY:
                raise APIKeyMissingError(
                    "CLAIMMD_ACCOUNT_KEY is required for claim submission. "
                    "Set it in your .env file."
                )
            from claim_analyzer.integrations.claimmd.client import ClaimMDClient

            self._client = ClaimMDClient()
        return self._client

    def submit_claims(self, claim_ids: list[str]) -> SubmissionBatch:
        claims = Claim.objects.filter(
            pk__in=claim_ids,
            status__in=[ClaimStatus.VALIDATED, ClaimStatus.REVALIDATED],
        ).prefetch_related("lines")

        if not claims.exists():
            raise ClaimNotSubmittableError("No submittable claims found for given IDs")

        batch = SubmissionBatch.objects.create(
            claim_count=claims.count(),
            status=SubmissionStatus.SUBMITTING,
        )

        try:
            from claim_analyzer.integrations.claimmd.serializers import ClaimToClaimMDSerializer

            serializer = ClaimToClaimMDSerializer()
            claim_file = serializer.serialize_batch(claims)

            result = self.client.upload_claims(
                file_content=claim_file.encode("utf-8"),
                filename=f"batch_{batch.id}.json",
            )

            batch.status = SubmissionStatus.SUBMITTED
            batch.submitted_at = datetime.now(timezone.utc)
            batch.claimmd_batch_id = result.get("batch_id", "")
            batch.response_data = result
            batch.save()

            self._process_upload_response(claims, result, batch)

        except Exception as exc:
            logger.exception("Batch submission failed: %s", batch.id)
            batch.status = SubmissionStatus.FAILED
            batch.error_message = str(exc)
            batch.save()
            raise

        return batch

    def poll_status(self, batch: SubmissionBatch) -> dict:
        result = self.client.poll_responses(batch.last_response_id)

        new_response_id = result.get("last_responseid", batch.last_response_id)
        batch.last_response_id = new_response_id
        batch.save(update_fields=["last_response_id", "updated_at"])

        if "claims" in result:
            self._process_status_updates(result["claims"])

        return result

    @transaction.atomic
    def _process_upload_response(self, claims, result, batch):
        submitted_claims = result.get("claims", [])
        for claim_data in submitted_claims:
            pcn = claim_data.get("patient_control_number", "")
            try:
                claim = claims.get(patient_control_number=pcn)
                claim.claimmd_id = claim_data.get("claimmd_id", "")
                claim.status = ClaimStatus.SUBMITTED
                claim.submitted_at = datetime.now(timezone.utc)
                claim.submission_batch = batch
                claim.save(
                    update_fields=[
                        "claimmd_id",
                        "status",
                        "submitted_at",
                        "submission_batch",
                        "updated_at",
                    ]
                )
            except Claim.DoesNotExist:
                logger.warning("Upload response references unknown PCN: %s", pcn)

    def _process_status_updates(self, claim_updates: list[dict]):
        for update in claim_updates:
            claimmd_id = update.get("claimmd_id", "")
            try:
                claim = Claim.objects.get(claimmd_id=claimmd_id)
            except Claim.DoesNotExist:
                continue

            status_code = update.get("status", "")
            messages = update.get("messages", [])

            new_status = self._map_claimmd_status(status_code)
            if new_status:
                claim.status = new_status
                claim.save(update_fields=["status", "updated_at"])

            for msg in messages:
                if msg.get("type") == "rejection":
                    RejectionHistory.objects.create(
                        claim=claim,
                        rejection_code=msg.get("code", ""),
                        rejection_reason=msg.get("description", ""),
                        rejection_category=self._categorize_rejection(msg),
                        payer_id=claim.payer_id,
                        received_at=datetime.now(timezone.utc),
                        raw_response=msg,
                    )

    @staticmethod
    def _map_claimmd_status(status_code: str) -> str | None:
        mapping = {
            "A": ClaimStatus.ACKNOWLEDGED,
            "R": ClaimStatus.REJECTED,
            "P": ClaimStatus.PAID,
            "D": ClaimStatus.DENIED,
        }
        return mapping.get(status_code)

    @staticmethod
    def _categorize_rejection(msg: dict) -> str:
        code = msg.get("code", "")
        category_map = {
            "1": RejectionCategory.DEMOGRAPHICS,
            "2": RejectionCategory.DEMOGRAPHICS,
            "4": RejectionCategory.AUTHORIZATION,
            "16": RejectionCategory.CODING,
            "18": RejectionCategory.DUPLICATE,
            "29": RejectionCategory.TIMELY_FILING,
            "31": RejectionCategory.ELIGIBILITY,
            "50": RejectionCategory.PROVIDER,
        }
        return category_map.get(code, RejectionCategory.OTHER)
