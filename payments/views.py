from datetime import timedelta
from django.utils import timezone
import secrets
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework.exceptions import PermissionDenied
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import Payment, PaymentLink, CheckoutSession, Collection
from .service import create_payment, initialize_paystack_payment
from .serializers import (PaymentCreateSerializer,PaymentLinkSerializer,PaymentSerializer,CheckoutSessionSerializer,CollectionSerializer,)


@extend_schema(
    methods=["POST"],
    parameters=[
        OpenApiParameter(
            name="Idempotency-Key",
            type=str,
            location=OpenApiParameter.HEADER,
            required=True,
        )
    ],
)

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
                {"detail": "The Idempotency-Key header is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        idempotency_key = idempotency_key.strip()

        if len(idempotency_key) > 128:
            return Response(
                {"detail": "Idempotency-Key is too long."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment, created = create_payment(
            user=request.user,
            idempotency_key=idempotency_key,
            **serializer.validated_data,
        )

        checkout_data = initialize_paystack_payment(payment) if created else None

        return Response(
            {
                "payment": PaymentSerializer(payment).data,
                "checkout": checkout_data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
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
        return PaymentLink.objects.filter(merchant__owner=self.request.user)

    def perform_create(self, serializer):
        merchant = getattr(self.request.user, "merchant_profile", None)
        if merchant is None:
            raise PermissionDenied("You need a merchant profile to create payment links.")

        slug = secrets.token_urlsafe(8)
        while PaymentLink.objects.filter(slug=slug).exists():
            slug = secrets.token_urlsafe(8)

        serializer.save(merchant=merchant, slug=slug)

class PaymentLinkDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PaymentLinkSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "slug"

    def get_queryset(self):
        return PaymentLink.objects.filter(merchant__owner=self.request.user)

class CheckoutSessionCreateView(generics.CreateAPIView):
    serializer_class = CheckoutSessionSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        payment_link = PaymentLink.objects.filter(
            slug=self.kwargs.get("slug"),
            is_active=True,
        ).first()

        if not payment_link:
            return Response(
                {"detail": "Payment link not found or inactive."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if payment_link.expires_at and payment_link.expires_at <= timezone.now():
            return Response(
                {"detail": "Payment link has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session = CheckoutSession.objects.create(
            payment_link=payment_link,  
            payment_email=serializer.validated_data["payment_email"],
            amount=payment_link.amount,
            currency=payment_link.currency,
            expires_at=timezone.now() + timedelta(minutes=30),
        )

        return Response(
            CheckoutSessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


class CollectionListView(generics.ListAPIView):
    serializer_class = CollectionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        merchant = getattr(self.request.user, "merchant_profile", None)
        if merchant is None:
            return Collection.objects.none()

        return Collection.objects.filter(
            checkout_session__Payment_link__merchant=merchant
        ).order_by("-created_at")
