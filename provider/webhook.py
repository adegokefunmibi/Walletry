import json
import hmac
import hashlib
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from .models import (
    PaymentProvider,
    ProviderTransaction,
    ProviderRefund,
    WebhookEvent,
    TransactionStatus,
    RefundStatus,
    WebhookStatus,
)

from .paystack import PaystackClient
from .flutterwave import FlutterwaveClient

from .normalization import normalize_payment_verification

from .exceptions import (
    ProviderAuthenticationError,
    ProviderResponseError,
)

def verify_paystack_signature(*, payload, signature):

    if not signature:
        raise ProviderAuthenticationError(
            "Missing Paystack webhook signature."
        )

    secret_key = settings.PAYSTACK_SECRET_KEY

    if not secret_key:
        raise ProviderAuthenticationError(
            "Paystack secret key is not configured."
        )

    expected_signature = hmac.new(
        secret_key.encode("utf-8"),
        payload,
        hashlib.sha512,
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        signature,
    ):
        raise ProviderAuthenticationError(
            "Invalid Paystack webhook signature."
        )

    return True


def verify_flutterwave_signature(*, signature):

    if not signature:
        raise ProviderAuthenticationError(
            "Missing Flutterwave webhook signature."
        )

    secret_hash = getattr(
        settings,
        "FLUTTERWAVE_WEBHOOK_SECRET_HASH",
        None,
    )

    if not secret_hash:
        raise ProviderAuthenticationError(
            "Flutterwave webhook secret is not configured."
        )

    if not hmac.compare_digest(
        str(secret_hash),
        str(signature),
    ):
        raise ProviderAuthenticationError(
            "Invalid Flutterwave webhook signature."
        )

    return True

def store_webhook_event(
    *,
    provider_name,
    event_type,
    payload,
    event_reference,
):

    try:
        provider = PaymentProvider.objects.get(
            name=provider_name,
        )

    except PaymentProvider.DoesNotExist:
        raise ProviderResponseError(
            "Payment provider does not exist."
        )

    if not event_reference:
        raise ProviderResponseError(
            "Webhook event reference is missing."
        )

    event, created = WebhookEvent.objects.get_or_create(
        provider=provider,
        event_reference=event_reference,
        defaults={
            "event_type": event_type,
            "payload": payload,
            "status": WebhookStatus.RECEIVED,
        },
    )

    return event, created

def mark_event_processing(event_id):

    with transaction.atomic():

        event = WebhookEvent.objects.select_for_update().get(
            id=event_id
        )

        if event.status in (
            WebhookStatus.PROCESSED,
            WebhookStatus.PROCESSING,
        ):
            return False

        event.status = WebhookStatus.PROCESSING
        event.attempts += 1
        event.failure_reason = None

        event.save(
            update_fields=[
                "status",
                "attempts",
                "failure_reason",
            ]
        )

        return True


def mark_event_processed(event_id):

    WebhookEvent.objects.filter(
        id=event_id,
    ).update(
        status=WebhookStatus.PROCESSED,
        processed_at=timezone.now(),
        failure_reason=None,
    )


def mark_event_failed(event_id, reason):

    WebhookEvent.objects.filter(
        id=event_id,
    ).update(
        status=WebhookStatus.FAILED,
        failure_reason=str(reason)[:5000],
    )

def process_payment_webhook(event):

    payload = event.payload
    data = payload.get("data", {})

    provider_name = event.provider.name


    if provider_name == "PAYSTACK":

        reference = data.get("reference")

    elif provider_name == "FLUTTERWAVE":

        reference = data.get("tx_ref")

    else:
        raise ProviderResponseError(
            "Unsupported payment provider."
        )

    if not reference:
        raise ProviderResponseError(
            "Payment reference is missing from webhook."
        )

    try:
        payment = ProviderTransaction.objects.select_related(
            "provider"
        ).get(
            merchant_reference=reference,
            provider=event.provider,
        )

    except ProviderTransaction.DoesNotExist:
        raise ProviderResponseError(
            "Matching payment transaction does not exist."
        )


    if payment.status == TransactionStatus.SUCCESS:
        return payment


    if provider_name == "PAYSTACK":

        verification_reference = (
            payment.provider_reference
            or payment.merchant_reference
        )

        client = PaystackClient()

    else:

        transaction_id = data.get("id")

        if not transaction_id:
            raise ProviderResponseError(
                "Flutterwave transaction ID is missing."
            )

        verification_reference = str(transaction_id)

        client = FlutterwaveClient()

    try:

        if provider_name == "PAYSTACK":

            response = client.verify_payment(
                reference=verification_reference,
            )

        else:

            response = client.verify_payment(
                transaction_id=verification_reference,
            )

        result = normalize_payment_verification(
            provider_name,
            response,
        )

    finally:
        client.close()

    if result.get("reference") != payment.merchant_reference:
        raise ProviderResponseError(
            "Payment reference mismatch."
        )

    if result.get("amount") != payment.amount:
        raise ProviderResponseError(
            "Payment amount mismatch."
        )

    if result.get("currency") != payment.currency:
        raise ProviderResponseError(
            "Payment currency mismatch."
        )

    if result["status"] not in (
        TransactionStatus.SUCCESS,
        TransactionStatus.FAILED,
        TransactionStatus.PENDING,
        TransactionStatus.UNKNOWN,
    ):
        raise ProviderResponseError(
            "Unexpected payment status."
        )

    with transaction.atomic():

        payment = ProviderTransaction.objects.select_for_update().get(
            id=payment.id,
        )

        if payment.status == TransactionStatus.SUCCESS:
            return payment

        payment.status = result["status"]

        payment.provider_transaction_id = (
            result.get("provider_transaction_id")
            or payment.provider_transaction_id
        )

        if result["status"] == TransactionStatus.FAILED:
            payment.failure_reason = (
                "Payment was rejected by the provider."
            )

        elif result["status"] == TransactionStatus.SUCCESS:
            payment.failure_reason = None

        payment.save(
            update_fields=[
                "status",
                "provider_transaction_id",
                "failure_reason",
                "updated_at",
            ]
        )

    return payment

def process_refund_webhook(event):

    data = event.payload.get("data", {})

    provider_refund_id = data.get("id")

    if provider_refund_id is None:
        raise ProviderResponseError(
            "Provider refund reference is missing."
        )

    refund = ProviderRefund.objects.filter(
        payment__provider=event.provider,
        provider_refund_reference=str(provider_refund_id),
    ).first()

    if not refund:
        return None

    
    return refund


def process_webhook_event(event):

    if not mark_event_processing(event.id):
        return {
            "processed": False,
            "message": "Event already processed or being processed.",
        }

    try:

        event_type = event.event_type.lower()

        if event_type in (
            "charge.success",
            "charge.completed",
        ):
            process_payment_webhook(event)

        elif event_type in (
            "refund.processed",
            "charge.refund",
        ):
            process_refund_webhook(event)

        else:
            mark_event_processed(event.id)

            return {
                "processed": True,
                "message": "Event received but no handler was registered.",
            }

        mark_event_processed(event.id)

        return {
            "processed": True,
            "message": "Webhook processed successfully.",
        }

    except Exception as exc:

        mark_event_failed(
            event.id,
            str(exc),
        )

        raise


def handle_paystack_webhook(*, payload, signature):

    verify_paystack_signature(
        payload=payload,
        signature=signature,
    )

    try:
        data = json.loads(payload.decode("utf-8"))

    except (ValueError, UnicodeDecodeError) as exc:
        raise ProviderResponseError(
            "Invalid Paystack webhook payload."
        ) from exc

    event_type = data.get("event")

    if not event_type:
        raise ProviderResponseError(
            "Paystack webhook event type is missing."
        )

    event_reference = hashlib.sha256(
        payload
    ).hexdigest()

    event, created = store_webhook_event(
        provider_name="PAYSTACK",
        event_type=event_type,
        payload=data,
        event_reference=event_reference,
    )

    if not created:
        return {
            "processed": False,
            "duplicate": True,
            "message": "Duplicate webhook event.",
        }

    result = process_webhook_event(event)

    return {
        "processed": result["processed"],
        "duplicate": False,
        "message": result["message"],
    }


def handle_flutterwave_webhook(*, payload, signature):

    verify_flutterwave_signature(
        signature=signature,
    )

    try:
        data = json.loads(payload.decode("utf-8"))

    except (ValueError, UnicodeDecodeError) as exc:
        raise ProviderResponseError(
            "Invalid Flutterwave webhook payload."
        ) from exc

    event_type = data.get("event")

    if not event_type:
        raise ProviderResponseError(
            "Flutterwave webhook event type is missing."
        )

    event_reference = hashlib.sha256(
        payload
    ).hexdigest()

    event, created = store_webhook_event(
        provider_name="FLUTTERWAVE",
        event_type=event_type,
        payload=data,
        event_reference=event_reference,
    )

    if not created:
        return {
            "processed": False,
            "duplicate": True,
            "message": "Duplicate webhook event.",
        }

    result = process_webhook_event(event)

    return {
        "processed": result["processed"],
        "duplicate": False,
        "message": result["message"],
    }
