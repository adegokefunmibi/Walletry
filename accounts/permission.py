
from rest_framework.permissions import BasePermission


class IsAccountOwner(BasePermission):

    def has_object_permission(self, request, view, obj):
        owner_id = getattr(obj, "user_id", None)

        if owner_id is None:
            owner_id = getattr(obj, "pk", None)

        return owner_id == request.user.pk
