from django.db import models
import uuid
from django.conf import settings

class Status(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PROCESSING = "PROCESSING", "Processing"
    SUCCEEDED = "SUCCEEDED", "Succeeded"
    FAILED = "FAILED", "Failed"
    CANCELED = "CANCELED", "Canceled"

class RefundType(models.TextChoices):
    FULL= "FULL", "full"
    PARTIAL= "PARTIAL", "partial"    



class Refund(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    payment = models.ForeignKey("payments.Payment", on_delete=models.PROTECT,related_name="refunds")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="refunds")
    reference = models.CharField(max_length=200, unique=True)
    provider_reference = models.CharField(max_length=100, null=True, blank=True, unique=True)
    amount = models.DecimalField(max_digits=20,decimal_places=2)
    currency = models.CharField(max_length=3, default="NGN")
    refund_type = models.CharField(max_length=10,choices=RefundType.choices,default=RefundType.PARTIAL)
    status = models.CharField(max_length=12,choices=Status.choices,default=Status.PENDING)
    reason = models.TextField(blank=True)
    failure_reason = models.TextField(blank=True)
    idempotency_key = models.CharField(max_length=200, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True,blank=True)


    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["payment", "status"]),
            models.Index(fields=["requested_by", "created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="refund_amount_positive",
            ),
            models.UniqueConstraint(
                fields=["requested_by", "idempotency_key"],
                condition=models.Q(idempotency_key__isnull=False),
                name="unique_refund_idempotency_key_per_user",
            ),
        ]

    def __str__(self):
        return f"{self.reference} - {self.status}"

