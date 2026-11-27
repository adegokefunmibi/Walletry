import uuid
from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.db.models import Sum
from payments.models import Payment, Status as PaymentStatus
from .models import Refund, Status as RefundStatus, RefundType


@transaction.atomic
def create_refund(
    *,
    payment_id,
    request_by,
    amount,
    idempotency_key,
    reason=""
):

    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError("Invalid refund amount.")

    if not amount.is_finite() or amount <= 0:
        raise ValidationError("Refund amount must be positive.")


    if amount != amount.quantize(Decimal("0.01")):
        raise ValidationError(
            "Refund amount cannot have more than two decimal places."
        )


    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        raise ValidationError("An idempotency key is required.")

    idempotency_key = idempotency_key.strip()

    if len(idempotency_key) > 200:
        raise ValidationError("Idempotency key is too long.")


    try:
        payment = Payment.objects.select_for_update().get(
            id=payment_id,
            user=request_by
        )
    except Payment.DoesNotExist:
        raise ValidationError("Payment not found.")


    existing = Refund.objects.filter(
        requested_by=request_by,
        idempotency_key=idempotency_key
    ).first()

    if existing:
        if existing.payment_id != payment.id:
            raise ValidationError(
                "This idempotency key was used for another payment."
            )

        if existing.amount != amount:
            raise ValidationError(
                "This idempotency key was used with a different amount."
            )

        return existing


    if payment.status != PaymentStatus.SUCCEEDED:
        raise ValidationError(
            "Refunds can only be requested for successful payments."
        )


    refunded = Refund.objects.filter(
        payment=payment,
        status__in=[
            RefundStatus.PENDING,
            RefundStatus.PROCESSING,
            RefundStatus.SUCCEEDED,
        ]
    ).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")


    remaining_amount = payment.amount - refunded

    if remaining_amount <= 0:
        raise ValidationError(
            "This payment has already been fully refunded."
        )

    if amount > remaining_amount:
        raise ValidationError(
            f"Refund exceeds remaining refundable amount "
            f"of {remaining_amount} {payment.currency}."
        )


    refund_type = (
        RefundType.FULL
        if amount == remaining_amount
        else RefundType.PARTIAL
    )


    try:
        refund = Refund.objects.create(
            payment=payment,
            requested_by=request_by,
            reference=f"REF-{uuid.uuid4().hex[:12].upper()}",
            amount=amount,
            currency=payment.currency,
            status=RefundStatus.PENDING,
            refund_type=refund_type,
            reason=reason,
            idempotency_key=idempotency_key,
        )

    except IntegrityError:

        existing = Refund.objects.filter(
            requested_by=request_by,
            idempotency_key=idempotency_key
        ).first()

        if existing:
            if (
                existing.payment_id != payment.id
                or existing.amount != amount
            ):
                raise ValidationError(
                    "This idempotency key was already used "
                    "with different refund details."
                )

            return existing

        raise

    return refund
