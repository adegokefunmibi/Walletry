import requests
from django.conf import settings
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


class PaystackClient(BaseProviderClient):

    BASE_URL = "https://api.paystack.co"

    def __init__(self):

        super().__init__(
            base_url=self.BASE_URL,
            secret_key=settings.PAYSTACK_SECRET_KEY,
        )

    def initialize_payment(
        self,
        *,
        email,
        amount,
        reference,
        callback_url=None
    ):

        payload = {
            "email": email,
            "amount": amount,
            "reference": reference,
        }

        if callback_url:
            payload["callback_url"] = callback_url

        response = self._request(
            "POST",
            "/transaction/initialize",
            payload,
        )

        if not response.get("status"):
            raise ProviderResponseError(
                response.get("message", "Payment initialization failed.")
            )

        return response["data"]

    def verify_payment(self, *, reference):

        response = self._request(
            "GET",
            f"/transaction/verify/{reference}",
        )

        if not response.get("status"):
            raise ProviderResponseError(
                response.get("message", "Payment verification failed.")
            )

        return response["data"]

    def refund_payment(
        self,
        *,
        transaction_reference,
        amount=None
    ):

        payload = {
            "transaction": transaction_reference,
        }

        if amount is not None:
            payload["amount"] = amount

        response = self._request(
            "POST",
            "/refund",
            payload,
        )

        if not response.get("status"):
            raise ProviderResponseError(
                response.get("message", "Refund initialization failed.")
            )

        return response["data"]


class FlutterwaveClient(BaseProviderClient):

    BASE_URL = "https://api.flutterwave.com/v3"

    def __init__(self):

        super().__init__(
            base_url=self.BASE_URL,
            secret_key=settings.FLUTTERWAVE_SECRET_KEY,
        )

    def initialize_payment(
        self,
        *,
        email,
        amount,
        currency,
        reference,
        redirect_url
    ):

        payload = {
            "tx_ref": reference,
            "amount": str(amount),
            "currency": currency,
            "redirect_url": redirect_url,
            "customer": {
                "email": email,
            },
        }

        response = self._request(
            "POST",
            "/payments",
            payload,
        )

        if response.get("status") != "success":
            raise ProviderResponseError(
                response.get("message", "Payment initialization failed.")
            )

        return response["data"]

    def verify_payment(self, *, transaction_id):

        response = self._request(
            "GET",
            f"/transactions/{transaction_id}/verify",
        )

        if response.get("status") != "success":
            raise ProviderResponseError(
                response.get("message", "Payment verification failed.")
            )

        return response["data"]

    def refund_payment(
        self,
        *,
        transaction_id,
        amount=None
    ):

        payload = {}

        if amount is not None:
            payload["amount"] = str(amount)

        response = self._request(
            "POST",
            f"/transactions/{transaction_id}/refund",
            payload,
        )

        if response.get("status") != "success":
            raise ProviderResponseError(
                response.get("message", "Refund initialization failed.")
            )

        return response["data"]