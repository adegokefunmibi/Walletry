import uuid
from rest_framework import serializers
from .models import Refund
from payments.models import Payment


class RefundSerializer(serializers.ModelSerializer):
    payment = serializers.PrimaryKeyRelatedField(queryset=Payment.objects.all())

    class Meta:
        model = Refund
        fields = [
            "id",
            "payment",
            "amount",
            "currency",
            "refund_type",
            "reason",
            "status",
            "reference",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "currency",
            "refund_type",
            "status",
            "reference",
            "created_at",
        ]

    def validate_payment(self, value):
        request = self.context["request"]

        if value.user != request.user:
            raise serializers.ValidationError(
                "You can only request a refund for your own payment."
            )

        return value

    def validate(self, attrs):
        payment = attrs.get("payment")
        amount = attrs.get("amount")

        if payment and amount is not None:
            if amount > payment.amount:
                raise serializers.ValidationError({
                    "amount": "Refund amount cannot exceed the original payment amount."
                })

        return attrs
