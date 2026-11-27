from django.urls import path
from .views import LedgerTransactionCreateView  

urlpatterns = [
    path("transactions/", LedgerTransactionCreateView.as_view(), name="ledger-transaction-create"),
]