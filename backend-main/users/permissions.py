
from rest_framework.permissions import BasePermission
from system_configuration.enums import ApprovalStatus
from users.utils import get_user_and_position_groups


def RolePermission(prefix: str, allowed_roles: list[str]):
    """
    Factory returning a permission class that checks:
    - User is authenticated
    - User belongs to one of the allowed roles
    - Superusers bypass all checks
    """

    required_groups = {f"{prefix}_{role}" for role in allowed_roles}

    class _RolePermission(BasePermission):
        def has_permission(self, request, view):
            user = request.user

            # Allow superusers to bypass all permission checks
            if user.is_authenticated and user.is_superuser:
                return True

            # User must be authenticated and have a profile with a hotel
            profile = getattr(user, "profile", None)
            position = getattr(profile, "position", None)
            hotel = getattr(position, "hotel", None)
            if not (
                user.is_authenticated
                and hotel is not None
                and position is not None
                and position.status == ApprovalStatus.APPROVED
            ):
                return False

            # Now check group membership
            user_groups = get_user_and_position_groups(request.user)
            return bool(required_groups & user_groups)

    return _RolePermission


def IsViewer(prefix: str):
    """
    Allows if user is in VIEWER, APPROVER, or INITIATOR group.
    """
    return RolePermission(prefix, ["VIEWER", "APPROVER", "INITIATOR"])


def IsApprover(prefix: str):
    """
    Allows if user is in APPROVER group only.
    """
    return RolePermission(prefix, ["APPROVER"])


def IsInitiator(prefix: str):
    """
    Allows if user is in INITIATOR group only.
    """
    return RolePermission(prefix, ["INITIATOR"])
