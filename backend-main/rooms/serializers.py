from rest_framework import serializers
from .models import Room, RoomBooking, GuestFolio, FolioCharge, FolioPayment
from users.serializers import HotelSerializer


class RoomSerializer(serializers.ModelSerializer):
    hotel_name = serializers.CharField(source="hotel.name", read_only=True)
    
    class Meta:
        model = Room
        fields = [
            "id", "hotel", "hotel_name", "room_number", "room_type",
            "floor", "capacity", "price_per_night", "status",
            "amenities", "description", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at", "hotel_name", "hotel"]

    def create(self, validated_data):
        from users.utils import get_user_hotel
        
        user = self.context["request"].user
        hotel = get_user_hotel(user)
        
        if not hotel:
            raise serializers.ValidationError(
                "User is not associated with any hotel. Please contact administrator."
            )
        
        validated_data["hotel"] = hotel
        validated_data["created_by"] = user
        return super().create(validated_data)


class RoomBookingSerializer(serializers.ModelSerializer):
    room_number = serializers.CharField(source="room.room_number", read_only=True)
    room_type = serializers.CharField(source="room.room_type", read_only=True)
    nights = serializers.SerializerMethodField()
    
    class Meta:
        model = RoomBooking
        fields = [
            "id", "room", "room_number", "room_type", "guest_name",
            "guest_email", "guest_phone", "check_in_date", "check_out_date",
            "number_of_guests", "total_amount", "status", "special_requests",
            "nights", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at", "room_number", "room_type", "nights"]

    def get_nights(self, obj):
        return obj.calculate_nights()

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)

    def validate(self, data):
        if data["check_out_date"] <= data["check_in_date"]:
            raise serializers.ValidationError(
                "Check-out date must be after check-in date"
            )
        room = data.get("room")
        if room and data.get("number_of_guests", 1) > room.capacity:
            raise serializers.ValidationError(
                "Number of guests cannot exceed room capacity."
            )
        return data


class FolioChargeSerializer(serializers.ModelSerializer):
    class Meta:
        model = FolioCharge
        fields = [
            "id", "folio", "category", "description",
            "amount", "date", "created_at"
        ]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class FolioPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = FolioPayment
        fields = [
            "id", "folio", "amount", "payment_method",
            "transaction_id", "remarks", "payment_date", "created_at"
        ]
        read_only_fields = ["id", "created_at", "payment_date"]

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)

    def validate(self, data):
        folio = data["folio"]
        if data["amount"] <= 0:
            raise serializers.ValidationError("Payment amount must be greater than zero.")

        already_paid = sum(payment.amount for payment in folio.payments.all())
        outstanding = folio.total - already_paid
        if data["amount"] > outstanding:
            raise serializers.ValidationError("Payment amount cannot exceed outstanding balance.")
        return data


class GuestFolioSerializer(serializers.ModelSerializer):
    charges = FolioChargeSerializer(many=True, read_only=True)
    payments = FolioPaymentSerializer(many=True, read_only=True)
    booking_id = serializers.UUIDField(source="booking.id", read_only=True)
    
    class Meta:
        model = GuestFolio
        fields = [
            "id", "booking", "booking_id", "guest_name", "room_number",
            "check_in_date", "check_out_date", "subtotal", "tax",
            "service_charge", "total", "payment_status",
            "charges", "payments", "created_at", "updated_at"
        ]
        read_only_fields = [
            "id", "subtotal", "tax", "service_charge", "total",
            "payment_status", "created_at", "updated_at", "booking_id"
        ]


class CreateBookingWithFolioSerializer(serializers.Serializer):
    """Serializer for creating a booking and its folio in one request"""
    room_id = serializers.UUIDField()
    guest_name = serializers.CharField(max_length=200)
    guest_email = serializers.EmailField()
    guest_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    check_in_date = serializers.DateField()
    check_out_date = serializers.DateField()
    number_of_guests = serializers.IntegerField(min_value=1)
    special_requests = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        if data["check_out_date"] <= data["check_in_date"]:
            raise serializers.ValidationError(
                "Check-out date must be after check-in date"
            )
        
        # Check if room exists
        try:
            room = Room.objects.get(id=data["room_id"])
            if room.status != "AVAILABLE":
                raise serializers.ValidationError(
                    f"Room is not available. Current status: {room.status}"
                )
            if data["number_of_guests"] > room.capacity:
                raise serializers.ValidationError(
                    f"Room capacity exceeded. Max allowed: {room.capacity}."
                )
        except Room.DoesNotExist:
            raise serializers.ValidationError("Room not found")

        return data
