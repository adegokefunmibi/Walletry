from rest_framework import serializers
from .models import Payment,PaymentLink,CheckoutSession,Collection

class PaymentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model=Payment
        fields=[
            'amount',
            'currency',
            'description',
        ]

def validate_amount(self,value):
    if value <=0:
        raise serializers.ValidationError(
            "Amount must be greater than zero"
        )
    return value

def validate_currency(self,value):
    if value != "NGN":
        raise serializers.ValidationError(
            "Only NGN payment are supported currently"
        )
    return value


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model=Payment
        fields=[
            
            'id',
            'user',
            'reference',
            'idempotency_key',
            'amount',
            'currency',
            'description',
            'status',
            'provider_reference',
            'customer_email',
            'failure_reason',
            'paid_at',
            'created_at',
            'updated_at'
        ]
        read_only_fields=fields

class PaymentLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentLink
        fields = [
            "id",
            "title",
            "description",
            "amount",
            "currency",
            "slug",
            "is_active",
            "expires_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]
        
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return value
    
class CheckoutSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckoutSession
        fields = [
            'id',
            'payment_link',
            'token',
            'payment_email',
            'amount',
            'currency',
            'status',
            'expires_at',
            'created_at',
        ]
        read_only_fields = [
            "id",
            "token",
            "amount",
            "payment_link"
            "currency",
            "status",
            "expires_at",
            "created_at",
        ]

class CollectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Collection
        fields = [
            'id',
            'checkout_session',
            'expected_amount',
            'observed_amount',
            'currency',
            'status',
            'created_at',   
            'updated_at',
        ]
        read_only_fields = fields 

