import uuid
from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from payments.models import Payment, Status as PaymentStatus
from .models import Refunds, Status as RefundStatus, RefundType


@transaction.atomic
def create_refund(
    *,
    payment_id,
    request_by,
    amount,
    idempotendency_key,
    reason=""
):
    
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError("Invalid refund amount") 

    if amount.is_finite() or amount <=0:
        raise ValidationError("Refund amount must be positive")

    if not isinstance(idempotency_key,str) or not idempotency_key.strip():
        raise ValidationError("An idempotency_key must be required")

    idempotency_key=idempotency_key.strip()
    if len(idempotency_key) >200:
        raise ValidationError("Idempotency key is too long")

    try:
        payment = Payment.objects.select_for_update().get(
            id = payment_id,
            user = request_by
        )
    except Payment.DoesNotExist:
        raise ValidationError("Payment not found")

    existing = Refunds.objects.filter(
        payment=payment,
        requested_by=request_by,
        idempotency_key=idempotency_key
    ).first()

    if existing:
        if(existing.payment.id != payment.id or existing.requested_by.id != request_by.id):
            raise ValidationError("Idempotency key already used for a different payment or user")

        return existing

    if payment.status != PaymentStatus.SUCCEEDED:
        raise ValidationError("Refunds can only be created for successful payments")

    reserved = Refunds.objects.filter(
        payment=payment,
        status__in=[RefundStatus.PENDING, RefundStatus.PROCESSING]
    ).aggregate(total_reserved=Sum("amount"))["total_reserved"] or Decimal("0.00")

    remaining_amount = payment.amount - reserved

    if amount > remaining_amount:
        raise ValidationError(
            f"Refund amount exceeds the remaining refundable amount"
            f"amount of {remaining_amount} {payment.currency}"
        )

    refund_type = (
        RefundType.FULL
        if amount == payment.amount
        else RefundType.PARTIAL
    )

    refund = Refunds.objects.create(
        payment=payment,
        requested_by=request_by,
        reference=str(uuid.uuid4()),
        amount=amount,
        currency=payment.currency,
        status=RefundStatus.PENDING,
        refund_type=refund_type,
        reason=reason,
        idempotency_key=idempotency_key,
    )

    return refund







