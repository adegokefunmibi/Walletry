from django.db import models
import uuid
import secrets
from django.conf import settings

def generate_token():
    return secrets.token_urlsafe(32)

class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        SUCCEEDED = "SUCCEEDED", "Succeeded"
        FAILED = "FAILED", "Failed"
        CANCELED = "CANCELED", "Canceled"

class Payment(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False,)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="payments")
    reference = models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    idempotency_key = models.CharField(max_length=128)
    amount = models.DecimalField(max_digits=12,decimal_places=2)
    currency = models.CharField(max_length=3,default="NGN")
    description = models.CharField(max_length=255,blank=True)
    status = models.CharField(max_length=20,choices=Status.choices,default=Status.PENDING,db_index=True)
    provider_reference = models.CharField(max_length=255,blank=True,null=True)
    customer_email = models.EmailField(blank=True,null=True)
    failure_reason = models.CharField(max_length=255,blank=True)
    paid_at = models.DateTimeField(blank=True,null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "idempotency_key"],
                name="unique_payment_idempotency_per_user",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="payment_amount_must_be_positive",
            ),
        ]

    def __str__(self):
        return f"{self.reference} - {self.status}"


class PaymentLink(models.Model):
     id = models.URLField(primary_key=True, default=uuid.uuid4, editable=False)
     merchant = models.ForeignKey("accounts.MerchantProfile", on_delete=models.PROTECT, related_name="payments_links")
     title = models.CharField(max_length=255)
     description = models.TextField(blank=True)
     amount = models.DecimalField(max_digits=12, decimal_places=2)
     currency = models.CharField(max_length=3, default="NGN")
     slug = models.SlugField(max_length=255, unique=True)
     is_active = models.BooleanField(default=True)
     expires_at = models.DateTimeField(null=True, blank=True)
     created_at = models.DateTimeField(auto_now_add=True)
     updated_at = models.DateTimeField(auto_now=True)

     class Meta:
          ordering = ["-created_at"]
          indexes = [models.Index(fields=["merchant","is_active"])]

          def __str__(self):
               return self.title

          
class CheckoutSession(models.Model):
     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
     Payment_link = models.ForeignKey(PaymentLink, on_delete=models.PROTECT, related_name="checkout_sessions")
     token = models.CharField(max_length=64, unique=True, default=generate_token, editable=False)
     payment_email = models.EmailField()
     amount = models.DecimalField(max_digits=12, decimal_places=2)
     currency = models.CharField(max_length=3, default="NGN")
     status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
     provider_reference = models.CharField(max_length=255, unique=True, blank=True, null=True)
     expires_at = models.DateTimeField(null=True, blank=True)
     created_at = models.DateTimeField(auto_now_add=True)
     updated_at = models.DateTimeField(auto_now=True)

     class Meta:
            ordering = ["-created_at"]
            indexes = [models.Index(fields=["Payment_link","status"]), models.Index(fields=["expires_at"])]

            def __str__(self):
                 return f"Checkout Session {self.id} - {self.status}"


class Collection(models.Model):
     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
     checkout_session = models.ForeignKey(CheckoutSession, on_delete=models.PROTECT, related_name="collections")
     expected_amount = models.DecimalField(max_digits=12, decimal_places=2)
     obserserved_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
     currency = models.CharField(max_length=3, default="NGN")
     status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
     provider_reference = models.CharField(max_length=255, unique=True, blank=True, null=True)
     provider_reference = models.CharField(max_length=255, unique=True, blank=True, null=True)
     paid_at = models.DateTimeField(blank=True, null=True)
     created_at = models.DateTimeField(auto_now_add=True)
     updated_at = models.DateTimeField(auto_now=True)            

     class Meta:
            ordering = ["-created_at"]
            constraints = [models.UniqueConstraint(fields=["checkout_session", "status"], name="unique_Successful_collection_per_session")]
            indexes = [models.Index(fields=["status", "created_at"])]

            def __str__(self):
                 return f"Collection {self.id} - {self.status}"
     
