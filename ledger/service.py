from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import LedgerAccount, LedgerEntry, LedgerTransaction

def post_ledger_transaction(
        transaction_type: str,
        reference: str,
        amount: Decimal,
        debit_account: LedgerAccount,
        credit_account: LedgerAccount,
        description: str = "",
):
    if not amount.is_finite() or amount <=0:
        raise ValidationError("Amount must be a positive finite number")

    if debit_account.pk == credit_account.pk:
        raise ValidationError("Debit and credit accounts must be different.")

    if debit_account.currency != credit_account.currency:
        raise ValidationError("Both accounts must be the same currency.")
    
    with transaction.atomic():
        

    
    
    



