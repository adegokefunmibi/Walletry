from decimal import Decimal
from .models import (PaymentProvider,ProviderTransaction,TransactionStatus)
from .factory import get_provider_client
from .normalization import normalize_payment_initialization
from .references import generate_payment_reference
from .exceptions import ProviderResponseError


def initialize_payment(
    *,
    provider_name,
    email,
    amount,
    currency,
    callback_url=None,
    metadata=None,
):


    amount = Decimal(str(amount))

    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")

    provider = PaymentProvider.objects.get(
        name=provider_name,
        is_active=True,
    )

    reference = generate_payment_reference()
    payment = ProviderTransaction.objects.create(
        provider=provider,
        merchant_reference=reference,
        amount=amount,
        currency=currency.upper(),
        status=TransactionStatus.INITIALIZED,
        metadata=metadata or {},
    )

    client = get_provider_client(provider)

    try:
        if provider_name == "PAYSTACK":

            provider_amount = int(amount * 100)

            response = client.initialize_payment(
                email=email,
                amount=provider_amount,
                reference=reference,
                callback_url=callback_url,
            )

        elif provider_name == "FLUTTERWAVE":

            if not callback_url:
                raise ValueError(
                    "Flutterwave requires a redirect URL."
                )

            response = client.initialize_payment(
                email=email,
                amount=amount,
                currency=currency.upper(),
                reference=reference,
                redirect_url=callback_url,
            )

        else:
            raise ProviderResponseError(
                "Unsupported payment provider."
            )

        normalized = normalize_payment_initialization(
            provider_name,
            response,
        )

        if not normalized.get("checkout_url"):
            raise ProviderResponseError(
                "Provider did not return a checkout URL."
            )

        payment.provider_reference = (
            normalized.get("reference") or reference
        )

        payment.checkout_url = normalized["checkout_url"]
        payment.status = TransactionStatus.PENDING
        payment.metadata = {
            **payment.metadata,
            "provider_initialization": normalized.get(
                "raw_response", {}
            ),
        }

        payment.save(
            update_fields=[
                "provider_reference",
                "checkout_url",
                "status",
                "metadata",
                "updated_at",
            ]
        )

        return {
            "transaction_id": payment.id,
            "reference": payment.merchant_reference,
            "provider": provider.name,
            "checkout_url": payment.checkout_url,
            "status": payment.status,
        }

    except Exception as exc:

        payment.status = TransactionStatus.UNKNOWN
        payment.failure_reason = str(exc)
        payment.save(
            update_fields=[
                "status",
                "failure_reason",
                "updated_at",
            ]
        )

        raise

    finally:
        client.close()
