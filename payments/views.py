from rest_framework import generics,permissions,status,serializers
from rest_framework.response import Response
from django.utils import timezone   
from.models import Payment, PaymentLink,CheckoutSession,Collection
from .service import create_payment
from .serializers import PaymentCreateSerializer, PaymentLinkSerializer,PaymentSerializer,CheckoutSessionSerializer,CollectionSerializer


class PaymentListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(
            user=self.request.user
        ).order_by("-created_at")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PaymentCreateSerializer

        return PaymentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        idempotency_key = request.headers.get("Idempotency-Key")

        if not idempotency_key or not idempotency_key.strip():
            return Response(
                {
                    "detail": (
                        "The Idempotency-Key header is required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(idempotency_key) > 128:
            return Response(
                {"detail": "Idempotency-Key is too long."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment, created = create_payment(
            user=request.user,
            idempotency_key=idempotency_key.strip(),
            **serializer.validated_data,
        )

        response_serializer = PaymentSerializer(payment)

        return Response(
            response_serializer.data,
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            ),
        )


class PaymentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "reference"

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)

class PaymentLinkListView(generics.ListCreateAPIView):
    serializer_class = PaymentLinkSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PaymentLink.objects.filter(merchant__user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(merchant=self.request.user.merchant_profile)


class CheckoutSessionCreateView(generics.CreateAPIView):
    serializer_class = CheckoutSessionSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        PaymentLink = PaymentLink.objects.filter(slug=self.kwargs.get("slug"), is_active=True).first()
        if not PaymentLink:
            return Response(
                {"detail": "Payment link not found or inactive."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if (PaymentLink.expires_at and PaymentLink.expires_at <= timezone.now()):
            return Response(
                {"detail": "Payment link has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session = CheckoutSession.objects.create(
            Payment_link=PaymentLink,
            payment_email=serializer.validated_data["payment_email"],
            amount=PaymentLink.amount,
            currency=PaymentLink.currency,
            expires_at=timezone.now() + timezone.timedelta(minutes=30),
        )
        return Response(
            CheckoutSessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )

class CollectionListView(generics.ListAPIView):
    serializer_class = CollectionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Collection.objects.filter(checkout_session__Payment_link__merchant__owner=self.request.user).order_by("-created_at")    


