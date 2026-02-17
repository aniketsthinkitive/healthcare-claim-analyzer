import logging
from typing import Any

import httpx

from claim_analyzer.conf import app_settings
from claim_analyzer.integrations.claimmd.exceptions import (
    ClaimMDAuthError,
    ClaimMDError,
    ClaimMDRateLimitError,
)
from claim_analyzer.integrations.claimmd.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class ClaimMDClient:
    """HTTP client for ClaimMD REST API."""

    UPLOAD_ENDPOINT = "/services/upload/"
    RESPONSE_ENDPOINT = "/services/response/"
    ELIGIBILITY_ENDPOINT = "/services/eligdata/"
    MODIFY_ENDPOINT = "/services/modify/"
    APPEAL_ENDPOINT = "/services/appeal/"
    PAYER_LIST_ENDPOINT = "/services/payerlist/"

    def __init__(
        self,
        account_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 30.0,
    ):
        self.account_key = account_key or app_settings.CLAIMMD_ACCOUNT_KEY
        self.base_url = base_url or app_settings.CLAIMMD_API_BASE_URL
        self.timeout = timeout
        self.rate_limiter = RateLimiter(
            max_requests=app_settings.CLAIMMD_RATE_LIMIT,
            window_seconds=60,
        )
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={"Accept": "application/json"},
        )

    def upload_claims(self, file_content: bytes, filename: str) -> dict[str, Any]:
        self.rate_limiter.acquire()
        response = self._client.post(
            self.UPLOAD_ENDPOINT,
            data={"AccountKey": self.account_key},
            files={"File": (filename, file_content)},
        )
        return self._handle_response(response)

    def poll_responses(self, last_response_id: str = "0") -> dict[str, Any]:
        self.rate_limiter.acquire()
        response = self._client.post(
            self.RESPONSE_ENDPOINT,
            data={
                "AccountKey": self.account_key,
                "ResponseID": last_response_id,
            },
        )
        return self._handle_response(response)

    def check_eligibility(self, eligibility_params: dict) -> dict[str, Any]:
        self.rate_limiter.acquire()
        data = {"AccountKey": self.account_key, **eligibility_params}
        response = self._client.post(self.ELIGIBILITY_ENDPOINT, data=data)
        return self._handle_response(response)

    def get_payer_list(self, payer_id: str | None = None) -> dict[str, Any]:
        self.rate_limiter.acquire()
        data = {"AccountKey": self.account_key}
        if payer_id:
            data["PayerID"] = payer_id
        response = self._client.post(self.PAYER_LIST_ENDPOINT, data=data)
        return self._handle_response(response)

    def submit_appeal(self, appeal_params: dict) -> dict[str, Any]:
        self.rate_limiter.acquire()
        data = {"AccountKey": self.account_key, **appeal_params}
        response = self._client.post(self.APPEAL_ENDPOINT, data=data)
        return self._handle_response(response)

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        if response.status_code == 429:
            raise ClaimMDRateLimitError("ClaimMD rate limit exceeded")
        if response.status_code == 401:
            raise ClaimMDAuthError("Invalid ClaimMD AccountKey")
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ClaimMDError(f"ClaimMD API error: {exc}") from exc
        return response.json()

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
