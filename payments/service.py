from .models import Payment
from rest_framework.exceptions import APIException as ApiException
from django.db import transaction

class IdempotencyKeyConflict(ApiException):
    status_code = 409
    default_detail = "A payment with the same idempotency key already exists."
    default_code = "idempotency_key_conflict"

@transaction.atomic
def create_payment(*, user, idempotency_key, amount, currency="NGN", description=""):
    payment, created = Payment.objects.get_or_create(
        user=user,
        idempotency_key=idempotency_key,
        defaults={
            "amount": amount,
            "currency": currency,
            "description": description,
        },
    )

    if not created:
        same_request = (
            payment.amount == amount
            and payment.currency == currency
            and payment.description == description
        )
        if not same_request:
            raise IdempotencyKeyConflict()

        return payment, created
            



