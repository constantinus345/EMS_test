from decimal import Decimal

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class UpstreamServiceError(Exception):
    """Raised when an upstream gateway or market API fails."""


def build_pooled_session(*, retries: int = 2) -> requests.Session:
    session = requests.Session()
    retry_policy = Retry(
        total=retries,
        backoff_factor=0.3,
        status_forcelist=(502, 503, 504),
        allowed_methods=frozenset(["GET"]),
    )
    adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20, max_retries=retry_policy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


class SiteGatewayClient:
    """Pooled HTTP client for sending setpoints to a site PLC gateway."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout: tuple[float, float] = (3.0, 10.0),
    ) -> None:
        self.base_url = (base_url or settings.SITE_GATEWAY_BASE_URL).rstrip("/")
        self.timeout = timeout
        self._session = build_pooled_session(retries=0)

    def send_setpoint(
        self,
        *,
        plant_code: str,
        target_mw: Decimal,
        idempotency_key: str,
    ) -> dict:
        url = f"{self.base_url}/v1/plants/{plant_code}/setpoint"
        try:
            response = self._session.post(
                url,
                json={"target_mw": str(target_mw)},
                headers={"Idempotency-Key": idempotency_key},
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            raise UpstreamServiceError(f"Site gateway error for {plant_code}: {exc}") from exc
