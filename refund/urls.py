from django.urls import path
from .views import RefundCreateView

urlpatterns = [
    path("refunds/create/", RefundCreateView.as_view(), name="create-refund"),
    ]
