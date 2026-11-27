from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import LedgerAccount, LedgerEntry, LedgerTransaction,EntryType,TransactionStatus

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

    if not debit_account.is_active or not credit_account.is_active:
        raise ValidationError("Both accounts must be active.")

    if debit_account.pk == credit_account.pk:
        raise ValidationError("Debit and credit accounts must be different.")
    
    with transaction.atomic():
        if debit_account.currency != credit_account.currency:
            raise ValidationError("Both accounts must have the same currency.")


        debit_account = LedgerAccount.objects.select_for_update().get(pk=debit_account.pk)
        credit_account = LedgerAccount.objects.select_for_update().get(pk=credit_account.pk)

        if debit_account.balance < amount:
            raise ValidationError("Insufficient balance.")

        debit_account.balance -= amount
        credit_account.balance += amount

        debit_account.save(update_fields=["balance"])
        credit_account.save(update_fields=["balance"])

        ledger_transaction = LedgerTransaction.objects.create(
            reference=reference,
            transaction_type=transaction_type,
            description=description,
            )
        LedgerEntry.objects.create(
            account=debit_account,
            transaction=ledger_transaction,
            entry_type=EntryType.DEBIT,
            amount=amount,
            references=reference,
            description=description
        )
        LedgerEntry.objects.create(
            account=credit_account,
            transaction=ledger_transaction,
            entry_type=EntryType.CREDIT,
            amount=amount,
            references=reference,
            description=description
        )

        ledger_transaction.status = TransactionStatus.POSTED
        ledger_transaction.posted_at = timezone.now()
        ledger_transaction.save(update_fields=["status", "posted_at"])

        return ledger_transaction
