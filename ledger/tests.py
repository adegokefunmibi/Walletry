from django.test import TestCase
from django.db import IntegrityError
from decimal import Decimal
from django.core.exceptions import ValidationError
from .models import LedgerAccount,AccountType,LedgerTransaction
from .service import post_ledger_transaction
from unittest.mock import patch


class LedgerTransactionTest(TestCase):

    def setUp(self):

        self.debit_account =LedgerAccount.objects.create(account_type=AccountType.WALLET,balance=Decimal("50000.00"))
        self.credit_account = LedgerAccount.objects.create(account_type=AccountType.BANK,balance=Decimal("20000.00"))

        print(self.debit_account.pk)
        print(self.credit_account.pk)

    def test_successful_ledger_transaction(self):
        print("Debit ID:", self.debit_account.id)
        print("Credit ID:", self.credit_account.id)

        self.assertNotEqual(
            self.debit_account.pk,
            self.credit_account.pk
        )

        ledger_transaction = post_ledger_transaction(
            transaction_type="COLLECTION",
            reference = "TEST-001",
            amount = Decimal("10000.00"),
            debit_account = self.debit_account,
            credit_account = self.credit_account,
            description = "Test wallet transfer",
        )
        self.debit_account.refresh_from_db()
        self.credit_account.refresh_from_db()

        self.assertEqual(self.debit_account.balance,Decimal("40000.00"))
        self.assertEqual(self.credit_account.balance,Decimal("30000.00"))

        self.assertEqual(ledger_transaction.status, "POSTED")
        self.assertIsNotNone(ledger_transaction.posted_at)

    def test_insufficient_balance(self):
        with self.assertRaises(ValidationError):
            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-002",
                amount=Decimal("60000.00"),
                debit_account=self.debit_account,
                credit_account=self.credit_account,
                description="Insufficient balance test",
            )

    def test_inactive_account(self):
        with self.assertRaises(ValidationError):
            self.debit_account.is_active = False
            self.debit_account.save()
            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-003",
                amount=Decimal("10000.00"),
                debit_account=self.debit_account,
                credit_account=self.credit_account,
                description="Inactive account test",
            )

    def test_same_debit_and_credit_accounts(self):
        with self.assertRaises(ValidationError):
            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-004",
                amount=Decimal("5000.00"),
                debit_account=self.debit_account,
                credit_account=self.debit_account,
                description="Same debit and credit accounts test",
            )

    def test_different_currency_accounts(self):
        with self.assertRaises(ValidationError):
            self.credit_account.currency = "USD"
            self.credit_account.save()

            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-005",
                amount=Decimal("5000.00"),
                debit_account=self.debit_account,
                credit_account=self.credit_account,
                description="Different currency accounts test",
            )        

    def test_invalid_transation_amount(self):
        with self.assertRaises(ValidationError):
            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-006",
                amount=Decimal("-500.00"),
                debit_account=self.debit_account,
                credit_account=self.credit_account,
                description="Invalid transation amount test",
            )

    def test_zero_transation_amount(self):
        with self.assertRaises(ValidationError):
            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-007",
                amount=Decimal("0.00"),
                debit_account=self.debit_account,
                credit_account=self.credit_account,
                description="Zero transaction amount test",
            )


    def test_duplicate_transaction_reference(self):
        post_ledger_transaction(
            transaction_type="COLLECTION",
            reference="TEST-008",
            amount=Decimal("5000.00"),
            debit_account=self.debit_account,
            credit_account=self.credit_account,
        )

        with self.assertRaises(IntegrityError):
            post_ledger_transaction(
                transaction_type="COLLECTION",
                reference="TEST-008",
                amount=Decimal("5000.00"),
                debit_account=self.debit_account,
                credit_account=self.credit_account,
            )        


    def test_transaction_rollback(self):
        with patch(
            "ledger.service.LedgerEntry.objects.create",
            side_effect=RuntimeError("Simulated failure")
        ):
            with self.assertRaises(RuntimeError):
                post_ledger_transaction(
                    transaction_type="COLLECTION",
                    reference="TEST-009",
                    amount=Decimal("10000.00"),
                    debit_account=self.debit_account,
                    credit_account=self.credit_account,
                )

        self.debit_account.refresh_from_db()
        self.credit_account.refresh_from_db()

        self.assertEqual(
            self.debit_account.balance,
            Decimal("50000.00")
        )

        self.assertEqual(
            self.credit_account.balance,
            Decimal("20000.00")
        )

        self.assertFalse(
            LedgerTransaction.objects.filter(
                reference="TEST-009"
            ).exists()
        )


        



