from django.contrib import admin
from .models import Room, RoomBooking, GuestFolio, FolioCharge, FolioPayment


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ["room_number", "hotel", "room_type", "floor", "status", "price_per_night"]
    list_filter = ["hotel", "room_type", "status"]
    search_fields = ["room_number", "hotel__name"]


@admin.register(RoomBooking)
class RoomBookingAdmin(admin.ModelAdmin):
    list_display = ["id", "guest_name", "room", "check_in_date", "check_out_date", "status"]
    list_filter = ["status", "check_in_date"]
    search_fields = ["guest_name", "guest_email", "room__room_number"]


@admin.register(GuestFolio)
class GuestFolioAdmin(admin.ModelAdmin):
    list_display = ["id", "guest_name", "room_number", "total", "payment_status"]
    list_filter = ["payment_status"]
    search_fields = ["guest_name", "room_number"]


@admin.register(FolioCharge)
class FolioChargeAdmin(admin.ModelAdmin):
    list_display = ["folio", "category", "description", "amount", "date"]
    list_filter = ["category", "date"]


@admin.register(FolioPayment)
class FolioPaymentAdmin(admin.ModelAdmin):
    list_display = ["folio", "amount", "payment_method", "payment_date"]
    list_filter = ["payment_method", "payment_date"]
