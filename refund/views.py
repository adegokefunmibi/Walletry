from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from .serializers import RefundSerializer
from .service import create_refund
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.utils import extend_schema

@extend_schema(
    request=RefundSerializer,
    responses={201: RefundSerializer},
    parameters=[
        OpenApiParameter(
            name="Idempotency-Key",
            type=str,
            location=OpenApiParameter.HEADER,
            required=True,
        )
    ],
)
class RefundCreateView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RefundSerializer

    def post(self, request):

        serializer = RefundSerializer(
            data=request.data,
            context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        idempotency_key = request.headers.get("Idempotency-Key")
        
        if not idempotency_key or not idempotency_key.strip():
            raise ValidationError({"idempotency_key": "The Idempotency-Key header is required."})

        try:
            refund = create_refund(
                payment_id=serializer.validated_data["payment"].id,
                request_by=request.user,
                amount=serializer.validated_data["amount"],
                idempotency_key=idempotency_key,
                reason=serializer.validated_data.get("reason", "")
            )
        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(exc, "message_dict")
                else exc.messages
                if hasattr(exc, "messages")
                else str(exc)
            )

            raise ValidationError(detail)

        response_serializer = RefundSerializer(refund)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )
