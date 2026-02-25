import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal

from users.models import Hotel
from .enums import (
    RoomStatus, RoomType, BookingStatus,
    PaymentStatus, ChargeCategory, PaymentMethod
)


class Room(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hotel = models.ForeignKey(
        Hotel, on_delete=models.CASCADE, related_name="rooms"
    )
    room_number = models.CharField(max_length=20)
    room_type = models.CharField(
        max_length=20, choices=RoomType.choices, default=RoomType.STANDARD
    )
    floor = models.IntegerField()
    capacity = models.IntegerField(default=2)
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20, choices=RoomStatus.choices, default=RoomStatus.AVAILABLE
    )
    amenities = models.JSONField(default=list, blank=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="rooms_created"
    )

    class Meta:
        ordering = ["floor", "room_number"]
        unique_together = ["hotel", "room_number"]

    def __str__(self):
        return f"Room {self.room_number} - {self.hotel.name}"


class RoomBooking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(
        Room, on_delete=models.PROTECT, related_name="bookings"
    )
    guest_name = models.CharField(max_length=200)
    guest_email = models.EmailField()
    guest_phone = models.CharField(max_length=20, blank=True, null=True)
    check_in_date = models.DateField()
    check_out_date = models.DateField()
    number_of_guests = models.IntegerField(default=1)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20, choices=BookingStatus.choices, default=BookingStatus.PENDING
    )
    special_requests = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="bookings_created"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking {self.id} - {self.guest_name} - Room {self.room.room_number}"

    def calculate_nights(self):
        return (self.check_out_date - self.check_in_date).days

    def save(self, *args, **kwargs):
        if not self.total_amount:
            nights = self.calculate_nights()
            self.total_amount = self.room.price_per_night * nights
        super().save(*args, **kwargs)


class GuestFolio(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.OneToOneField(
        RoomBooking, on_delete=models.CASCADE, related_name="folio"
    )
    guest_name = models.CharField(max_length=200)
    room_number = models.CharField(max_length=20)
    check_in_date = models.DateField()
    check_out_date = models.DateField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    service_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(
        max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Folio {self.id} - {self.guest_name}"

    def calculate_totals(self):
        """Calculate subtotal, tax, service charge, and total"""
        charges = self.charges.all()
        self.subtotal = sum(charge.amount for charge in charges)
        self.tax = self.subtotal * Decimal("0.12")  # 12% tax
        self.service_charge = self.subtotal * Decimal("0.10")  # 10% service charge
        self.total = self.subtotal + self.tax + self.service_charge
        self.save()

    def update_payment_status(self):
        """Update payment status based on payments"""
        payments = self.payments.all()
        total_paid = sum(payment.amount for payment in payments)
        
        if total_paid >= self.total:
            self.payment_status = PaymentStatus.PAID
        elif total_paid > 0:
            self.payment_status = PaymentStatus.PARTIAL
        else:
            self.payment_status = PaymentStatus.UNPAID
        self.save()


class FolioCharge(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    folio = models.ForeignKey(
        GuestFolio, on_delete=models.CASCADE, related_name="charges"
    )
    category = models.CharField(
        max_length=20, choices=ChargeCategory.choices
    )
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="charges_created"
    )

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.category} - {self.description} - ${self.amount}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.folio.calculate_totals()

    def delete(self, *args, **kwargs):
        folio = self.folio
        super().delete(*args, **kwargs)
        folio.calculate_totals()


class FolioPayment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    folio = models.ForeignKey(
        GuestFolio, on_delete=models.CASCADE, related_name="payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(
        max_length=20, choices=PaymentMethod.choices
    )
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)
    payment_date = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="folio_payments_created"
    )

    class Meta:
        ordering = ["-payment_date"]

    def __str__(self):
        return f"Payment {self.id} - ${self.amount} - {self.payment_method}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.folio.update_payment_status()

    def delete(self, *args, **kwargs):
        folio = self.folio
        super().delete(*args, **kwargs)
        folio.update_payment_status()
