from django.urls import path
from .views import create_refund_view

urlpatterns = [
    path("", create_refund_view, name="create-refund"),
]
