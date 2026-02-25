

import logging
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone
from django.contrib.auth.tokens import PasswordResetTokenGenerator

from system_configuration.enums import ApprovalStatus
from users.models import UserModel


# Configure logging
logger = logging.getLogger(__name__)


def get_tokens_for_user(user):
    """Generate refresh and access tokens for a user."""
    try:
        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token
        expires_at = timezone.now().astimezone() + access_token.lifetime

        return {
            "refresh": str(refresh),
            "access": str(access_token),
            "expires_at": str(expires_at),
        }
    except Exception:
        logger.exception("Failed to generate tokens for user %s", user)
        return None


def blacklist_token(token_str):
    """Blacklist a given refresh token string."""
    try:
        token = RefreshToken(token_str)
        token.blacklist()
        return True
    except Exception:
        logger.exception("Failed to blacklist token: %s", token_str)
        return False


def verify_token(user, token):
    """Verify a one-time-use token (e.g., for activation)."""
    try:
        return account_activation_token.check_token(user, token)
    except Exception:
        logger.exception("Token verification failed for user %s", user)
        return False


def get_user_and_position_groups(user):
    """
    Returns a set of group names the user belongs to, including groups
    from the user's position if it is approved.
    """
    if not user or not user.is_authenticated:
        return set()

    # Get user's direct groups
    user_groups = set(user.groups.values_list("name", flat=True))

    # Initialize position_groups
    position_groups = set()

    # Try to get position groups if the position is approved
    try:
        position = user.profile.position
        if position and position.status == ApprovalStatus.APPROVED:
            position_groups = set(
                position.groups.values_list("name", flat=True))
    except AttributeError:
        pass

    return user_groups.union(position_groups)


def is_user_in_group(user, target_group):
    """
    Check if a user is in a specific group (directly or via position).
    """
    if not user or not user.is_authenticated:
        return False

    groups = get_user_and_position_groups(user)
    return target_group in groups


def get_user_hotel(user: UserModel):
    profile = getattr(user, "profile", None)
    position = getattr(profile, "position", None)
    user_hotel = getattr(position, "hotel", None)
    return user_hotel


# Token generator instance for email activation or password reset
account_activation_token = PasswordResetTokenGenerator()
