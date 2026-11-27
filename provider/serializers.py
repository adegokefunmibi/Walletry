from rest_framework import serializers
from .models import ProviderTransaction


class ProviderTransactionSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProviderTransaction
        fields = [
            "id",
            "provider",
            "amount",
            "currency",
            "status",
            "merchant_reference",
            "provider_reference",
            "created_at",
        ]
        read_only_fields = fields
