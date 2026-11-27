
from .base import BaseProviderClient
from django.conf import settings

from .exceptions import ProviderResponseError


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
        redirect_url,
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
                response.get(
                    "message",
                    "Payment initialization failed.",
                )
            )

        return response["data"]

    def verify_payment(self, *, transaction_id):

        response = self._request(
            "GET",
            f"/transactions/{transaction_id}/verify",
        )

        if response.get("status") != "success":
            raise ProviderResponseError(
                response.get(
                    "message",
                    "Payment verification failed.",
                )
            )

        return response["data"]

    def refund_payment(
        self,
        *,
        transaction_id,
        amount=None,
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
                response.get(
                    "message",
                    "Refund initialization failed.",
                )
            )

        return response["data"]
