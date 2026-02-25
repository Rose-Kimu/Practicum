
from django.db import models


class PackageStatus(models.TextChoices):
    DRAFT = "DRAFT",    "Draft"        # initial
    PENDING_REVIEW = "PENDING_REVIEW",  "Pending Review"  # awaiting approval
    ACTIVE = "ACTIVE", "Active"
    EXPIRED = "EXPIRED", "Expired"
    DELETED = "DELETED", "Deleted"

    @classmethod
    def values(cls):
        """Returns a list of status values."""
        return [status.value for status in cls]

    @classmethod
    def names(cls):
        """Returns a list of display names (human-readable)."""
        return [status.label for status in cls]

    @classmethod
    def as_list(cls):
        return [{"key": s.value, "label": s.label} for s in cls]

    @classmethod
    def allowed_transitions(cls):
        return {
            cls.DRAFT: {cls.PENDING_REVIEW},
            cls.PENDING_REVIEW: {cls.ACTIVE, cls.EXPIRED},
            # optional: resubmission
            cls.EXPIRED: {cls.PENDING_REVIEW},
            cls.ACTIVE: set(),  # terminal
        }


class PackageCategory(models.TextChoices):
    GENERAL = "GENERAL", "General"
    PREMIUM = "PREMIUM", "Premium"
    MULTI_FACILITY = "MULTI_FACILITY", "Multi-Facility(Combined)"

    @classmethod
    def values(cls):
        """Returns a list of status values."""
        return [status.value for status in cls]

    @classmethod
    def names(cls):
        """Returns a list of display names (human-readable)."""
        return [status.label for status in cls]

    @classmethod
    def as_list(cls):
        return [{"key": s.value, "label": s.label} for s in cls]


class MembershipActionEnums(models.TextChoices):
    CREATE = "CREATE", "Membership Created"
    EXTEND = "EXTEND", "Membership Extended"
    UPGRADE = "UPGRADE", "Upgraded to New Package"
    DOWNGRADE = "DOWNGRADE", "Downgraded Package"
    EXPIRE = "EXPIRE", "Membership Expired"
    CANCEL = "CANCEL", "Membership Cancelled"

    @classmethod
    def choices(cls):
        return [(key.value, key.name) for key in cls]

    @classmethod
    def values(cls):
        return [key.value for key in cls]

    @classmethod
    def as_list(cls):
        return [{"key": s.value, "label": s.label} for s in cls]
