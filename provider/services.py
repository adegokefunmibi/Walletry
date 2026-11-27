from .models import PaymentProvider, ProviderType
from .clients import PaystackClient, FlutterwaveClient
from .exceptions import ProviderError


def get_provider_client(provider_name):

    if provider_name == ProviderType.PAYSTACK:
        return PaystackClient()

    elif provider_name == ProviderType.FLUTTERWAVE:
        return FlutterwaveClient()

    raise ProviderError("Unsupported payment provider.")



def initialize_provider_payment(
    *,
    provider_name,
    email,
    amount,
    currency,
    reference,
    callback_url=None
):

    client = get_provider_client(provider_name)

    if provider_name == ProviderType.PAYSTACK:


        amount_in_kobo = int(amount * 100)

        return client.initialize_payment(
            email=email,
            amount=amount_in_kobo,
            reference=reference,
            callback_url=callback_url
        )

    elif provider_name == ProviderType.FLUTTERWAVE:

        return client.initialize_payment(
            email=email,
            amount=amount,
            currency=currency,
            reference=reference,
            redirect_url=callback_url
        )


def verify_provider_payment(
    *,
    provider_name,
    reference
):

    client = get_provider_client(provider_name)

    if provider_name == ProviderType.PAYSTACK:

        return client.verify_payment(
            reference=reference
        )

    raise ProviderError(
        "Verification method not yet implemented for this provider."
    )

def process_provider_refund(
    *,
    provider_name,
    transaction_reference,
    amount=None
):
    pass
