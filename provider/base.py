import requests
from .exceptions import (
    ProviderError,
    ProviderAuthenticationError,
    ProviderTimeoutError,
    ProviderResponseError,
    ProviderConfigurationError,
)


class BaseProviderClient:

    def __init__(self, base_url, secret_key):

        if not secret_key:
            raise ProviderConfigurationError(
                "Provider secret key is not configured."
            )

        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

        self.session.headers.update({
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def _request(self, method, endpoint, payload=None):

        url = f"{self.base_url}{endpoint}"

        try:

            response = self.session.request(
                method=method,
                url=url,
                json=payload,
                timeout=(5, 30),
            )

            if response.status_code in (401, 403):
                raise ProviderAuthenticationError(
                    "Provider authentication failed."
                )

            response.raise_for_status()

            try:
                data = response.json()

            except ValueError as exc:
                raise ProviderResponseError(
                    "Invalid provider response."
                ) from exc

            if not isinstance(data, dict):
                raise ProviderResponseError(
                    "Unexpected provider response format."
                )

            return data

        except requests.Timeout as exc:
            raise ProviderTimeoutError(
                "Provider request timed out."
            ) from exc

        except requests.RequestException as exc:
            raise ProviderError(
                "Unable to communicate with provider."
            ) from exc

    def close(self):
        self.session.close()
