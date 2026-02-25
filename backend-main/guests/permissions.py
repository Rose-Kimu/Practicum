from rest_framework.permissions import BasePermission


class IsGuest(BasePermission):
    """
    Permission to check if user is an authenticated guest
    """
    def has_permission(self, request, view):
        from .models import Guest
        return isinstance(request.user, Guest) and request.user.is_active
