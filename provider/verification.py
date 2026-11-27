from django.db import transaction as db_transaction
from .models import (ProviderTransaction,TransactionStatus)
from .factory import get_provider_client
from .normalization import normalize_payment_verification
from .exceptions import (ProviderResponseError)


def verify_payment(
    *,
    merchant_reference,
    provider_transaction_id=None,
):

    try:
        payment = ProviderTransaction.objects.select_related(
            "provider"
        ).get(
            merchant_reference=merchant_reference
        )
    except ProviderTransaction.DoesNotExist:
        raise ProviderResponseError(
            "Payment transaction does not exist."
        )

    if payment.status == TransactionStatus.SUCCESS:
        return {
            "reference": payment.merchant_reference,
            "status": payment.status,
            "amount": payment.amount,
            "currency": payment.currency,
            "already_verified": True,
        }

    provider_name = payment.provider.name

    if provider_name == "PAYSTACK":

        verification_reference = payment.provider_reference

        if not verification_reference:
            verification_reference = payment.merchant_reference

    elif provider_name == "FLUTTERWAVE":

        verification_reference = provider_transaction_id

        if not verification_reference:
            verification_reference = payment.provider_transaction_id

        if not verification_reference:
            raise ProviderResponseError(
                "Flutterwave transaction ID is required for verification."
            )

    else:
        raise ProviderResponseError(
            "Unsupported payment provider."
        )

    client = get_provider_client(payment.provider,allow_inactive=True)

    try:

        if provider_name == "PAYSTACK":

            response = client.verify_payment(
                reference=verification_reference
            )

        else:

            response = client.verify_payment(
                transaction_id=verification_reference
            )

        result = normalize_payment_verification(
            provider_name,
            response,
        )

    finally:
        client.close()

    if result.get("reference") != payment.merchant_reference:
        raise ProviderResponseError(
            "Payment reference does not match."
        )

    if result.get("amount") != payment.amount:
        raise ProviderResponseError(
            "Payment amount does not match."
        )

    if result.get("currency") != payment.currency:
        raise ProviderResponseError(
            "Payment currency does not match."
        )

    with db_transaction.atomic():

        payment = ProviderTransaction.objects.select_for_update().get(
            id=payment.id
        )

        if payment.status == TransactionStatus.SUCCESS:
            return {
                "reference": payment.merchant_reference,
                "status": payment.status,
                "amount": payment.amount,
                "currency": payment.currency,
                "already_verified": True,
            }

        payment.status = result["status"]

        payment.provider_transaction_id = (
            result.get("provider_transaction_id")
            or payment.provider_transaction_id
        )

        payment.failure_reason = (
            None if result["status"] == TransactionStatus.SUCCESS
            else f"Provider verification status: {result['status']}"
        )

        payment.metadata = {
            **payment.metadata,
            "verification": result.get("raw_response", {}),
        }

        payment.save(
            update_fields=[
                "status",
                "provider_transaction_id",
                "failure_reason",
                "metadata",
                "updated_at",
            ]
        )

    return {
        "transaction_id": payment.id,
        "reference": payment.merchant_reference,
        "provider": provider_name,
        "provider_transaction_id": payment.provider_transaction_id,
        "amount": payment.amount,
        "currency": payment.currency,
        "status": payment.status,
        "already_verified": False,
    }
