import uuid
from django.db import models
from django.db.models import Q


class ProviderType(models.TextChoices):
    PAYSTACK = "PAYSTACK", "Paystack"
    FLUTTERWAVE = "FLUTTERWAVE", "Flutterwave"


class TransactionStatus(models.TextChoices):
    INITIALIZED = "INITIALIZED", "Initialized"
    PENDING = "PENDING", "Pending"
    SUCCESS = "SUCCESS", "Successful"
    FAILED = "FAILED", "Failed"
    UNKNOWN = "UNKNOWN", "Unknown"


class RefundStatus(models.TextChoices):
    REQUESTED = "REQUESTED", "Requested"
    PENDING = "PENDING", "Pending"
    SUCCESS = "SUCCESS", "Successful"
    FAILED = "FAILED", "Failed"
    UNKNOWN = "UNKNOWN", "Unknown"


class WebhookStatus(models.TextChoices):
    RECEIVED = "RECEIVED", "Received"
    PROCESSING = "PROCESSING", "Processing"
    PROCESSED = "PROCESSED", "Processed"
    FAILED = "FAILED", "Failed"



class PaymentProvider(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4,editable=False)
    name = models.CharField(max_length=50, choices=ProviderType.choices, unique=True)
    is_active = models.BooleanField(default=True)
    supports_refunds = models.BooleanField(default=True)
    supports_webhooks = models.BooleanField(default=True)
    supports_payment_verification = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.get_name_display()


class ProviderTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey( PaymentProvider, on_delete=models.PROTECT, related_name="transactions")
    merchant_reference = models.CharField(max_length=100, unique=True)
    provider_reference = models.CharField(max_length=150, blank=True, null=True)
    provider_transaction_id = models.CharField(max_length=150, blank=True, null=True)
    amount = models.DecimalField(max_digits=20, decimal_places=6)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=20, choices=TransactionStatus.choices, default=TransactionStatus.INITIALIZED)
    checkout_url = models.URLField(max_length=500, blank=True, null=True)
    failure_reason = models.TextField(blank=True, null=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["provider", "status"]
            ),
            models.Index(
                fields=["merchant_reference"]
            ),
            models.Index(
                fields=["provider_reference"]
            ),
            models.Index(
                fields=["created_at"]
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="provider_transaction_amount_positive"
            )
        ]

        constraints += [
            models.UniqueConstraint(
                fields=["provider", "provider_reference"],
                condition=Q(provider_reference__isnull=False),
                name="unique_provider_payment_reference"
            ),
            models.UniqueConstraint(
                fields=["provider", "provider_transaction_id"],
                condition=Q(provider_transaction_id__isnull=False),
                name="unique_provider_transaction_id"
            )
        ]

    def __str__(self):
        return self.merchant_reference

class ProviderRefund(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4,editable=False)
    payment = models.ForeignKey(ProviderTransaction, on_delete=models.PROTECT, related_name="refunds")
    refund_reference = models.CharField(max_length=100, unique=True)
    provider_refund_reference = models.CharField(max_length=150, blank=True, null=True)
    amount = models.DecimalField( max_digits=20, decimal_places=6)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=20, choices=RefundStatus.choices, default=RefundStatus.REQUESTED)
    failure_reason = models.TextField( blank=True, null=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["payment", "status"]
            ),
            models.Index(
                fields=["refund_reference"]
            ),
            models.Index(
                fields=["created_at"]
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="provider_refund_amount_positive"
            )
        ]

    def __str__(self):
        return self.refund_reference


class WebhookEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(PaymentProvider, on_delete=models.PROTECT, related_name="webhook_events")
    event_reference = models.CharField(max_length=150, blank=True, null=True)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField()
    status = models.CharField(max_length=20, choices=WebhookStatus.choices, default=WebhookStatus.RECEIVED)
    attempts = models.PositiveIntegerField(default=0)
    failure_reason = models.TextField(blank=True, null=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(blank=True, null=True)

    class Meta:

        ordering = ["-received_at"]

        indexes = [
            models.Index(
                fields=["provider", "status"]
            ),
            models.Index(
                fields=["received_at"]
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["provider", "event_reference"],
                condition=Q(event_reference__isnull=False),
                name="unique_provider_webhook_event"
            )
        ]

    def __str__(self):
        return self.event_type
