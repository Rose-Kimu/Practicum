from django.db import models


class ApprovalStatus(models.TextChoices):
    DRAFT = "DRAFT",    "Draft"        # initial
    PENDING_REVIEW = "PENDING_REVIEW",  "Pending Review"  # awaiting approval
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"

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
            cls.PENDING_REVIEW: {cls.APPROVED, cls.REJECTED},
            cls.REJECTED: {cls.PENDING_REVIEW},  # optional: resubmission
            cls.APPROVED: set(),  # terminal
        }
