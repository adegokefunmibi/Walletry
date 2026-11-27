from decimal import Decimal, InvalidOperation

from .exceptions import ProviderResponseError


def _to_str_or_none(value):

    return str(value) if value is not None else None


def normalize_payment_initialization(provider, response):
    if provider == "PAYSTACK":
        return {
            "provider": provider,
            "reference": response.get("reference"),
            "checkout_url": response.get("authorization_url"),
            "provider_access_code": response.get("access_code"),
            "provider_transaction_id": _to_str_or_none(response.get("id")),
            "status": "PENDING",
            "raw_response": response,
        }

    elif provider == "FLUTTERWAVE":
        return {
            "provider": provider,
            "reference": response.get("tx_ref"),
            "checkout_url": response.get("link"),
            "provider_access_code": None,
            "provider_transaction_id": None,
            "status": "PENDING",
            "raw_response": response,
        }

    raise ProviderResponseError(
        f"Unsupported provider: {provider}"
    )


def normalize_payment_verification(provider, response):
    if provider == "PAYSTACK":
        status_mapping = {
            "success": "SUCCESS",
            "failed": "FAILED",
            "abandoned": "FAILED",
            "ongoing": "PENDING",
            "pending": "PENDING",
        }

        status = status_mapping.get(
            response.get("status"),
            "UNKNOWN",
        )

        try:
            amount = Decimal(str(response.get("amount"))) / Decimal("100")
        except (InvalidOperation, TypeError):
            raise ProviderResponseError(
                "Invalid payment amount from Paystack."
            )

        return {
            "provider": provider,
            "reference": response.get("reference"),
            "provider_transaction_id": _to_str_or_none(response.get("id")),
            "status": status,
            "amount": amount,
            "currency": response.get("currency"),
            "raw_response": response,
        }

    elif provider == "FLUTTERWAVE":
        status_mapping = {
            "successful": "SUCCESS",
            "failed": "FAILED",
            "pending": "PENDING",
            "cancelled": "FAILED",
        }

        status = status_mapping.get(
            response.get("status"),
            "UNKNOWN",
        )

        try:
            amount = Decimal(str(response.get("amount")))
        except (InvalidOperation, TypeError):
            raise ProviderResponseError(
                "Invalid payment amount from Flutterwave."
            )

        return {
            "provider": provider,
            "reference": response.get("tx_ref"),
            "provider_transaction_id": _to_str_or_none(response.get("id")),
            "status": status,
            "amount": amount,
            "currency": response.get("currency"),
            "raw_response": response,
        }

    raise ProviderResponseError(
        f"Unsupported provider: {provider}"
    )


def normalize_refund(provider, response):
    if provider == "PAYSTACK":
        status_mapping = {
            "pending": "PENDING",
            "processed": "SUCCESS",
            "processing": "PENDING",
            "failed": "FAILED",
        }

        return {
            "provider": provider,
            "refund_reference": _to_str_or_none(response.get("id")),
            "status": status_mapping.get(
                response.get("status"),
                "UNKNOWN",
            ),
            "raw_response": response,
        }

    elif provider == "FLUTTERWAVE":
        status_mapping = {
            "completed": "SUCCESS",
            "successful": "SUCCESS",
            "pending": "PENDING",
            "failed": "FAILED",
        }

        return {
            "provider": provider,
            "refund_reference": _to_str_or_none(response.get("id")),
            "status": status_mapping.get(
                response.get("status"),
                "UNKNOWN",
            ),
            "raw_response": response,
        }

    raise ProviderResponseError(
        f"Unsupported provider: {provider}"
    )