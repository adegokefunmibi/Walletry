
from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "user",
        "amount",
        "currency",
        "status",
        "created_at",
    )

    list_filter = ("status", "currency", "created_at")
    search_fields = (
        "reference",
        "user__email",
        "provider_reference",
        "idempotency_key",
    )
    readonly_fields = (
        "id",
        "reference",
        "user",
        "idempotency_key",
        "amount",
        "currency",
        "description",
        "status",
        "provider_reference",
        "failure_reason",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
