from .models import Payment
from rest_framework.exceptions import APIException as ApiException
from django.db import transaction
import requests
from django.conf import settings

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

def initialize_paystack_payment(payment):
    if payment.currency != "NGN":
        raise ApiException("only NGN payments are supported for now.")
    url = "https://api.paystack.co/transaction/initialize"
    header = {"Authorization": 
              f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                "content-Type":
                "application/json"}
    payload = {
        "email": payment.user.email,
        "amount": int(payment.amount*100),
        "reference": str(payment.reference),
        "currency": payment.currency,
    }

    try:
        response = requests.post(url, json=payload, headers=header, timeout=30)
        response.raise_for_status()
        result = response.json()

    except requests.RequestException as exc:
       raise ApiException(f"Paystack request failed: {exc}")

    if not result.get("status"):
        raise ApiException(result.get("message", "Paystack initialization failed"))

    return result["data"]
       

