
from .base import BaseProviderClient
from django.conf import settings

from .exceptions import ProviderResponseError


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
        callback_url=None,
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
                response.get(
                    "message",
                    "Payment initialization failed.",
                )
            )

        return response["data"]

    def verify_payment(self, *, reference):

        response = self._request(
            "GET",
            f"/transaction/verify/{reference}",
        )

        if not response.get("status"):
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
        transaction_reference,
        amount=None,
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
                response.get(
                    "message",
                    "Refund initialization failed.",
                )
            )

        return response["data"]
