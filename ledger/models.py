from django.db import models
import uuid


class AccountType(models.TextChoices):
    WALLET="WALLET", "Wallet"
    CASH="CASH", "Cash"
    BANK="BANK", "Bank"
    REVENUE="REVENUE", "Revenue"
    EXPENSE="EXPENSE", "Expense"



class LedgerAccount(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey("accounts.MerchantProfile", null=True,blank=True, on_delete=models.PROTECT, related_name="ledger_accounts")
    account_type = models.CharField(max_length=20, choices=AccountType.choices)
    currency = models.CharField(max_length=3, default="NGN")
    balance = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ledger Account"
        verbose_name_plural = "Ledger Accounts"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["merchant", "account_type", "currency"],
                name="unique_ledger_account_per_merchant",
                condition=models.Q(merchant__isnull=False),
            ),
            models.UniqueConstraint(
                fields=["account_type", "currency"],
                name="unique_system_ledger_account",
                condition=models.Q(merchant__isnull=True),
            ),
        ]

    def __str__(self):
        merchant_name = self.merchant.business_name if self.merchant else "System"
        return f"{merchant_name} - {self.account_type} - {self.currency}"


class EntryType(models.TextChoices):
        CREDIT="CREDIT", "Credit",
        DEBIT="DEBIT", "Debit"


class LedgerEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey("ledger.LedgerAccount", on_delete=models.PROTECT, related_name="ledger_entries")
    entry_type = models.CharField(max_length=10, choices=EntryType.choices)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    references = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    transaction = models.ForeignKey("ledger.LedgerTransaction", on_delete=models.PROTECT, related_name="entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ledger Entry"
        verbose_name_plural = "Ledger Entries"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="ledger_entry_amount_must_be_positive",
            ),
        ]

    def __str__(self):
        return f"{self.account} - {self.entry_type} - {self.amount}"



class TransactionType(models.TextChoices):
        COLLECTION="COLLECTION", "collection",
        REFUND="REFUND", "refund"


class TransactionStatus(models.TextChoices):
        PENDING= "PENDING", "Pending",
        POSTED="POSTED", "posted",
        FAILED="FAILED", "Failed",

        
class LedgerTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=255, unique=True)
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)
    status = models.CharField(max_length=20, choices=TransactionStatus.choices, default=TransactionStatus.PENDING)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    posted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Ledger Transaction"
        verbose_name_plural = "Ledger Transactions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} - {self.transaction_type} - {self.status}"


