import hmac
import hashlib
from decimal import Decimal
from unittest.mock import patch, Mock
from django.test import TestCase, override_settings
import responses
from .models import (
    PaymentProvider,
    ProviderTransaction,
    ProviderRefund,
    WebhookEvent,
    ProviderType,
    TransactionStatus,
    RefundStatus,
    WebhookStatus,
)
from .paystack import PaystackClient
from .flutterwave import FlutterwaveClient
from .factory import get_provider_client
from .payment import initialize_payment
from .verification import verify_payment
from .refund import initiate_refund

from .exceptions import (
    ProviderAuthenticationError,
    ProviderTimeoutError,

)


@override_settings(
    PAYSTACK_SECRET_KEY="test_paystack_secret",
    FLUTTERWAVE_SECRET_KEY="test_flutterwave_secret",
    FLUTTERWAVE_WEBHOOK_SECRET_HASH="test_webhook_hash",
)
class ProviderTestCase(TestCase):

    def setUp(self):

        self.paystack = PaymentProvider.objects.create(
            name=ProviderType.PAYSTACK,
            is_active=True,
            supports_refunds=True,
            supports_webhooks=True,
            supports_payment_verification=True,
        )

        self.flutterwave = PaymentProvider.objects.create(
            name=ProviderType.FLUTTERWAVE,
            is_active=True,
            supports_refunds=True,
            supports_webhooks=True,
            supports_payment_verification=True,
        )


    def test_factory_returns_paystack_client(self):

        client = get_provider_client("PAYSTACK")

        self.assertIsInstance(client, PaystackClient)

        client.close()

    def test_factory_returns_flutterwave_client(self):

        client = get_provider_client("FLUTTERWAVE")

        self.assertIsInstance(client, FlutterwaveClient)

        client.close()

    def test_factory_rejects_inactive_provider(self):

        self.paystack.is_active = False
        self.paystack.save()

        with self.assertRaises(Exception):

            get_provider_client(self.paystack)


    @responses.activate
    def test_paystack_payment_initialization(self):

        responses.add(
            responses.POST,
            "https://api.paystack.co/transaction/initialize",
            json={
                "status": True,
                "message": "Authorization URL created",
                "data": {
                    "authorization_url": "https://checkout.example.com",
                    "access_code": "ACCESS123",
                    "reference": "PAY-123",
                },
            },
            status=200,
        )

        client = PaystackClient()

        try:

            result = client.initialize_payment(
                email="test@example.com",
                amount=500000,
                reference="PAY-123",
            )

            self.assertEqual(
                result["reference"],
                "PAY-123",
            )

        finally:
            client.close()

    @responses.activate
    def test_paystack_authentication_failure(self):

        responses.add(
            responses.POST,
            "https://api.paystack.co/transaction/initialize",
            json={"message": "Unauthorized"},
            status=401,
        )

        client = PaystackClient()

        try:

            with self.assertRaises(
                ProviderAuthenticationError
            ):

                client.initialize_payment(
                    email="test@example.com",
                    amount=500000,
                    reference="PAY-123",
                )

        finally:
            client.close()


    @responses.activate
    def test_flutterwave_payment_initialization(self):

        responses.add(
            responses.POST,
            "https://api.flutterwave.com/v3/payments",
            json={
                "status": "success",
                "message": "Hosted Link",
                "data": {
                    "link": "https://checkout.example.com",
                },
            },
            status=200,
        )

        client = FlutterwaveClient()

        try:

            result = client.initialize_payment(
                email="test@example.com",
                amount=5000,
                currency="NGN",
                reference="PAY-123",
                redirect_url="https://example.com/callback",
            )

            self.assertEqual(
                result["link"],
                "https://checkout.example.com",
            )

        finally:
            client.close()

    def test_payment_transaction_creation(self):

        payment = ProviderTransaction.objects.create(
            provider=self.paystack,
            merchant_reference="PAY-TEST-001",
            amount=Decimal("5000.00"),
            currency="NGN",
        )

        self.assertEqual(
            payment.status,
            TransactionStatus.INITIALIZED,
        )

    def test_payment_amount_must_be_positive(self):

        payment = ProviderTransaction(
            provider=self.paystack,
            merchant_reference="PAY-TEST-002",
            amount=Decimal("-100"),
            currency="NGN",
        )

        with self.assertRaises(Exception):
            payment.full_clean()


    @patch("provider.payment.get_provider_client")
    def test_initialize_payment(self, mock_factory):

        mock_client = Mock()

        mock_client.initialize_payment.return_value = {
            "authorization_url": "https://checkout.example.com",
            "access_code": "ACCESS123",
            "reference": "PAY-TEST",
        }

        mock_factory.return_value = mock_client

        with patch(
            "provider.payment.generate_payment_reference",
            return_value="PAY-TEST",
        ):

            result = initialize_payment(
                provider_name="PAYSTACK",
                email="test@example.com",
                amount="5000.00",
                currency="NGN",
            )

        self.assertEqual(
            result["status"],
            TransactionStatus.PENDING,
        )

        self.assertEqual(
            result["checkout_url"],
            "https://checkout.example.com",
        )

        mock_client.close.assert_called_once()


    def test_paystack_valid_signature(self):

        from .webhook import verify_paystack_signature

        payload = b'{"event":"charge.success"}'

        signature = hmac.new(
            b"test_paystack_secret",
            payload,
            hashlib.sha512,
        ).hexdigest()

        self.assertTrue(
            verify_paystack_signature(
                payload=payload,
                signature=signature,
            )
        )

    def test_paystack_invalid_signature(self):

        from .webhook import verify_paystack_signature

        from .exceptions import ProviderAuthenticationError

        with self.assertRaises(
            ProviderAuthenticationError
        ):

            verify_paystack_signature(
                payload=b'{"event":"charge.success"}',
                signature="invalid",
            )

    def test_flutterwave_valid_signature(self):

        from .webhook import verify_flutterwave_signature

        self.assertTrue(
            verify_flutterwave_signature(
                signature="test_webhook_hash",
            )
        )

    def test_webhook_event_creation(self):

        event, created = WebhookEvent.objects.get_or_create(
            provider=self.paystack,
            event_reference="EVENT-001",
            defaults={
                "event_type": "charge.success",
                "payload": {
                    "event": "charge.success",
                },
            },
        )

        self.assertTrue(created)

        self.assertEqual(
            event.status,
            WebhookStatus.RECEIVED,
        )

    def test_duplicate_webhook_event(self):

        WebhookEvent.objects.create(
            provider=self.paystack,
            event_reference="EVENT-002",
            event_type="charge.success",
            payload={"event": "charge.success"},
        )

        event, created = WebhookEvent.objects.get_or_create(
            provider=self.paystack,
            event_reference="EVENT-002",
            defaults={
                "event_type": "charge.success",
                "payload": {},
            },
        )

        self.assertFalse(created)

    def test_refund_creation(self):

        payment = ProviderTransaction.objects.create(
            provider=self.paystack,
            merchant_reference="PAY-REFUND-001",
            amount=Decimal("5000.00"),
            currency="NGN",
            status=TransactionStatus.SUCCESS,
        )

        refund = ProviderRefund.objects.create(
            payment=payment,
            refund_reference="REF-001",
            amount=Decimal("1000.00"),
            currency="NGN",
        )

        self.assertEqual(
            refund.status,
            RefundStatus.REQUESTED,
        )

    @patch("requests.Session.request")
    def test_provider_timeout(self, mock_request):

        import requests

        mock_request.side_effect = requests.Timeout()

        client = PaystackClient()

        try:

            with self.assertRaises(
                ProviderTimeoutError
            ):

                client.initialize_payment(
                    email="test@example.com",
                    amount=500000,
                    reference="PAY-TIMEOUT",
                )

        finally:
            client.close()
