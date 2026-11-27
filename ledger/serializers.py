from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers
from .models import LedgerAccount, LedgerTransaction, TransactionType
from .service import post_ledger_transaction


class LedgerTransactionSerializer(serializers.Serializer):
    transaction_type = serializers.ChoiceField(choices=TransactionType.choices)
    reference = serializers.CharField(max_length=255)
    amount = serializers.DecimalField(max_digits=20, decimal_places=2, min_value=Decimal("0.01"))
    debit_account = serializers.PrimaryKeyRelatedField(queryset=LedgerAccount.objects.filter(is_active=True))
    credit_account = serializers.PrimaryKeyRelatedField(queryset=LedgerAccount.objects.filter(is_active=True))
    description = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        request = self.context.get("request")
        if request and request.user.is_authenticated:
            merchant_profile = getattr(request.user, "merchantprofile", None)
            if merchant_profile:
                accounts = LedgerAccount.objects.filter(
                    merchant=merchant_profile, is_active=True
                )
            else:
                accounts = LedgerAccount.objects.none()

            self.fields["debit_account"].queryset = accounts
            self.fields["credit_account"].queryset = accounts

    def validate_reference(self, value):
        if LedgerTransaction.objects.filter(reference=value).exists():
            raise serializers.ValidationError(
                "A transaction with this reference already exists."
            )
        return value

    def validate(self, attrs):
        if attrs["debit_account"] == attrs["credit_account"]:
            raise serializers.ValidationError(
                "Debit and credit accounts must be different."
            )
        return attrs  

    def create(self, validated_data):
        try:
            return post_ledger_transaction(**validated_data)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        except IntegrityError:
            raise serializers.ValidationError(
                {"reference": "This transaction reference already exists."}
            )