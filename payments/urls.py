from django.urls import path

from .views import (PaymentListCreateView,
                     PaymentDetailView,
                     PaymentLinkListView,
                     CheckoutSessionCreateView,
                     CollectionListView)

app_name = "payments"

urlpatterns = [
    path("payments/", PaymentListCreateView.as_view(), name="payment-list-create"),
    path("payments/<uuid:reference>/", PaymentDetailView.as_view(), name="payment-detail"),
    path("payment-links/", PaymentLinkListView.as_view(), name="payment-link-list-create"),
    path("payment-links/<slug:slug>/", PaymentLinkListView.as_view(), name="payment-link-detail"),
    path("payment-links/<slug:slug>/checkout-sessions/", CheckoutSessionCreateView.as_view(), name="checkout-session-list-create"),
    path("collections/", CollectionListView.as_view(), name="collection-list-create"),
]
