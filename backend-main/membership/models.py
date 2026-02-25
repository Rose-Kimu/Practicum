import random
import uuid
from django.db import models
from django.utils import timezone

from membership.enums import MembershipActionEnums, PackageCategory, PackageStatus
from membership.utils import generate_memorable_code
from users.models import Facility, Hotel
from django.conf import settings


class Package(models.Model):
    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    category = models.CharField(
        max_length=50, choices=PackageCategory.choices,
        default=PackageCategory.GENERAL)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.IntegerField()  # Duration of the package in days
    included_facilities = models.ManyToManyField(Facility, blank=True)
    status = models.CharField(max_length=20,
                              choices=PackageStatus.choices,
                              default=PackageStatus.DRAFT)
    maximum_visits = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="packages_initiated"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="packages_approved"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="packages_submitted",
    )

    def __str__(self):
        return f"{self.name} - {self.price} for {self.duration_days} days"

    def can_change_status_to(self, new_status):
        return new_status in PackageStatus.allowed_transitions().get(
            self.status, set()
        )


class Member(models.Model):
    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False)
    unique_id = models.CharField(max_length=6, unique=True)  # e.g., "3920"
    fullname = models.CharField(max_length=250)
    email = models.EmailField(blank=True, null=True,
                              unique=True, db_index=True)
    phone = models.CharField(max_length=20, blank=True,
                             null=True, unique=True, db_index=True)
    hotel = models.ForeignKey(Hotel, on_delete=models.PROTECT,
                              related_name="members", null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.fullname} ({self.unique_id})"

    @staticmethod
    def generate_unique_id():
        while True:
            new_id = generate_memorable_code()
            if not Member.objects.filter(unique_id=new_id).exists():
                return new_id

    def save(self, *args, **kwargs):
        if not self.unique_id:
            self.unique_id = self.generate_unique_id()
        super().save(*args, **kwargs)


class Membership(models.Model):
    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False)
    member = models.ForeignKey(
        Member, on_delete=models.CASCADE, related_name='memberships')
    assigned_package = models.ForeignKey(
        Package, on_delete=models.PROTECT, null=True, blank=True)
    package_price = models.DecimalField(max_digits=10, decimal_places=2)
    membership_start = models.DateField()
    membership_end = models.DateField()
    visits_remaining = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        blank=True, on_delete=models.SET_NULL)

    def is_active(self):
        return self.membership_end >= timezone.now().date()

    def __str__(self):
        return f"{self.member.unique_id} - ({self.membership_start} to {self.membership_end})"


class MembershipHistory(models.Model):

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    member = models.ForeignKey(
        Member, on_delete=models.CASCADE, related_name="membership_history")
    membership = models.ForeignKey(
        Membership, on_delete=models.CASCADE, related_name="history")
    action = models.CharField(
        max_length=20, choices=MembershipActionEnums.choices)
    package = models.ForeignKey(Package, on_delete=models.PROTECT)
    old_membership_end = models.DateField(null=True, blank=True)
    new_membership_end = models.DateField(null=True, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    timestamp = models.DateTimeField(auto_now_add=True)
    note = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.action} for {self.member} @ {self.timestamp.date()}"


class Attendance(models.Model):
    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False)
    membership = models.ForeignKey(
        Membership, on_delete=models.CASCADE, null=True,
        related_name='attendances')
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT)
    entry_time = models.DateTimeField()
    exit_time = models.DateTimeField(null=True, blank=True)
    staff_on_duty = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="attendances_monitored"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.membership.member.unique_id} - {self.facility} - {self.entry_time}"


class Payment(models.Model):
    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False)
    member = models.ForeignKey(
        Member, on_delete=models.CASCADE, to_field='unique_id',
        db_column='member_id', related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20)  # "Card", "Cash"
    membership_type = models.CharField(max_length=20)
    transaction_id = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.member.unique_id} - {self.membership_type} - {self.amount}"
