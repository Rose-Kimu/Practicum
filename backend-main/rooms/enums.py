from django.db import models


class RoomStatus(models.TextChoices):
    AVAILABLE = "AVAILABLE", "Available"
    OCCUPIED = "OCCUPIED", "Occupied"
    CLEANING = "CLEANING", "Cleaning"
    MAINTENANCE = "MAINTENANCE", "Maintenance"

    @classmethod
    def as_list(cls):
        return [{"value": choice[0], "label": choice[1]} for choice in cls.choices]


class RoomType(models.TextChoices):
    STANDARD = "STANDARD", "Standard"
    DELUXE = "DELUXE", "Deluxe"
    SUITE = "SUITE", "Suite"
    PRESIDENTIAL = "PRESIDENTIAL", "Presidential"

    @classmethod
    def as_list(cls):
        return [{"value": choice[0], "label": choice[1]} for choice in cls.choices]


class BookingStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    CONFIRMED = "CONFIRMED", "Confirmed"
    CHECKED_IN = "CHECKED_IN", "Checked In"
    CHECKED_OUT = "CHECKED_OUT", "Checked Out"
    CANCELLED = "CANCELLED", "Cancelled"

    @classmethod
    def as_list(cls):
        return [{"value": choice[0], "label": choice[1]} for choice in cls.choices]


class PaymentStatus(models.TextChoices):
    UNPAID = "UNPAID", "Unpaid"
    PARTIAL = "PARTIAL", "Partial"
    PAID = "PAID", "Paid"
    REFUNDED = "REFUNDED", "Refunded"

    @classmethod
    def as_list(cls):
        return [{"value": choice[0], "label": choice[1]} for choice in cls.choices]


class ChargeCategory(models.TextChoices):
    ROOM_REVENUE = "ROOM_REVENUE", "Room Revenue"
    FOOD_BEVERAGE = "F&B", "Food & Beverage"
    WELLNESS = "WELLNESS", "Wellness"
    FACILITIES = "FACILITIES", "Facilities"
    MISC = "MISC", "Miscellaneous"

    @classmethod
    def as_list(cls):
        return [{"value": choice[0], "label": choice[1]} for choice in cls.choices]


class PaymentMethod(models.TextChoices):
    CARD = "CARD", "Credit/Debit Card"
    CASH = "CASH", "Cash"
    MOBILE = "MOBILE", "Mobile Payment"
    BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"

    @classmethod
    def as_list(cls):
        return [{"value": choice[0], "label": choice[1]} for choice in cls.choices]
