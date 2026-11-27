from decimal import Decimal
from uuid import uuid4
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import (ProviderTransaction,ProviderRefund,TransactionStatus,RefundStatus)
from .factory import get_provider_client
from .exceptions import (ProviderError,ProviderResponseError)


def initiate_refund(
    *,
    merchant_reference,
    amount=None,
    metadata=None,
):

    with transaction.atomic():

        try:
            payment = ProviderTransaction.objects.select_for_update().select_related(
                "provider"
            ).get(
                merchant_reference=merchant_reference,
            )

        except ProviderTransaction.DoesNotExist:
            raise ProviderResponseError(
                "Payment transaction does not exist."
            )

        if payment.status != TransactionStatus.SUCCESS:
            raise ProviderResponseError(
                "Only successful payments can be refunded."
            )

        if not payment.provider.supports_refunds:
            raise ProviderResponseError(
                "This provider does not support refunds."
            )

        existing_refunds = payment.refunds.exclude(
            status__in=[
                RefundStatus.FAILED,
            ]
        )

        refunded_amount = sum(
            (refund.amount for refund in existing_refunds),
            Decimal("0"),
        )

        remaining_amount = payment.amount - refunded_amount

        if remaining_amount <= 0:
            raise ProviderResponseError(
                "Payment has already been fully refunded."
            )

        refund_amount = (
            Decimal(str(amount))
            if amount is not None
            else remaining_amount
        )

        if not refund_amount.is_finite() or refund_amount <= 0:
            raise ValidationError(
                "Refund amount must be greater than zero."
            )

        if refund_amount > remaining_amount:
            raise ProviderResponseError(
                "Refund amount exceeds the refundable balance."
            )

        refund = ProviderRefund.objects.create(
            payment=payment,
            refund_reference=f"REF-{uuid4().hex.upper()}",
            amount=refund_amount,
            currency=payment.currency,
            status=RefundStatus.REQUESTED,
            metadata=metadata or {},
        )

        payment_id = payment.id
        refund_id = refund.id
        provider_name = payment.provider.name
        provider_transaction_id = payment.provider_transaction_id
        provider_reference = payment.provider_reference

    client = None

    try:

        client = get_provider_client(provider_name)

        if provider_name == "PAYSTACK":

            reference = (
                provider_reference
                or payment.merchant_reference
            )

            response = client.refund_payment(
                transaction_reference=reference,
                amount=int(
                    refund_amount * Decimal("100")
                ),
            )

        elif provider_name == "FLUTTERWAVE":

            if not provider_transaction_id:
                raise ProviderResponseError(
                    "Flutterwave transaction ID is missing."
                )

            response = client.refund_payment(
                transaction_id=provider_transaction_id,
                amount=refund_amount,
            )

        else:
            raise ProviderResponseError(
                "Unsupported payment provider."
            )

        with transaction.atomic():

            refund = ProviderRefund.objects.select_for_update().get(
                id=refund_id,
            )

            refund.status = RefundStatus.PENDING
            refund.metadata = {
                **refund.metadata,
                "provider_response": response,
            }

            refund.save(
                update_fields=[
                    "status",
                    "metadata",
                    "updated_at",
                ]
            )

        return refund

    except ProviderError as exc:

        with transaction.atomic():

            refund = ProviderRefund.objects.select_for_update().get(
                id=refund_id,
            )

            refund.status = RefundStatus.UNKNOWN
            refund.failure_reason = str(exc)

            refund.save(
                update_fields=[
                    "status",
                    "failure_reason",
                    "updated_at",
                ]
            )

        raise

    finally:

        if client is not None:
            client.close()
