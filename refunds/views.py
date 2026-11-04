from decimal import Decimal
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.core.exceptions import ValidationError
from .service import create_refund

@api_view(["POST"])
@permission_classes(IsAuthenticated)
def create_refund_view(request):
    payment_id = request.data.get("payment_id")
    amount = request.data.get ("amount")
    idempotency_key = request.data.get("idempotency_key")
    reason = request.data.get("reason")

    if not payment_id or not amount or not idempotency_key:
        return Response({"error": "Payment_id, amount, and idempotency_key are required"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        refund = create_refund(
            payment_id=payment_id,
            request_by=request.user,
            amount=amount,
            idempotency_key=idempotency_key,
            reason=reason
        )
    except ValidationError as exc:
        return Response(
            {"errors": exc.message},
            status=status.HTTP_400_BAD_REQUEST
        )    
    return Response(
        {
        "id": str(refund.id),
        "reference": refund.reference,
        "amount": str(refund.amount),
        "currency": refund.currency,
        "refund_type": refund.refund_type,
        "status": refund.status,
        }
    )
        