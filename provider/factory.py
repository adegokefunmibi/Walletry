from .models import PaymentProvider, ProviderType
from .paystack import PaystackClient
from .flutterwave import FlutterwaveClient
from .exceptions import ProviderConfigurationError


PROVIDER_CLIENTS = {
    ProviderType.PAYSTACK: PaystackClient,
    ProviderType.FLUTTERWAVE: FlutterwaveClient,
}

def get_provider_client(provider, *, allow_inactive=False):

    if isinstance(provider, PaymentProvider):

        if not provider.is_active and not allow_inactive:
            raise ProviderConfigurationError(
                "Payment provider is inactive."
            )

        provider_name = provider.name

    else:
        provider_name = provider

    client_class = PROVIDER_CLIENTS.get(provider_name)

    if not client_class:
        raise ProviderConfigurationError(
            f"Unsupported payment provider: {provider_name}"
        )

    return client_class()