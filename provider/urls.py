from django.urls import path
from .views import (paystack_webhook_view,flutterwave_webhook_view)

app_name = "provider"

urlpatterns = [
    path("webhooks/paystack/", paystack_webhook_view, name="paystack-webhook"),
    path("webhooks/flutterwave/", flutterwave_webhook_view,name="flutterwave-webhook"),
]
