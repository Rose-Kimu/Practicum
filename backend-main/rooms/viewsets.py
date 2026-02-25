from rest_framework import status, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema, extend_schema_view

from system_configuration.viewsets import StandardizedModelViewSet, StandardizedResponseMixin
from system_configuration.shemas import StandardizedResponseSerializer
from users.permissions import IsInitiator, IsViewer
from users.utils import get_user_hotel

from .models import Room, RoomBooking, GuestFolio, FolioCharge, FolioPayment
from .serializers import (
    RoomSerializer, RoomBookingSerializer, GuestFolioSerializer,
    FolioChargeSerializer, FolioPaymentSerializer,
    CreateBookingWithFolioSerializer
)
from .enums import RoomStatus, BookingStatus


@extend_schema_view(
    list=extend_schema(
        summary="List all rooms",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve room details",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    ),
    create=extend_schema(
        summary="Create a room",
        request=RoomSerializer,
        responses={201: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    ),
    update=extend_schema(
        summary="Update a room",
        request=RoomSerializer,
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    ),
    partial_update=extend_schema(
        summary="Partially update a room",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    ),
)
class RoomViewSet(StandardizedModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsInitiator("CONFIGURATION")]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsViewer("CONFIGURATION")()]
        return [IsInitiator("CONFIGURATION")()]

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)
        if hotel:
            return Room.objects.filter(hotel=hotel).select_related("hotel")
        return Room.objects.none()

    @extend_schema(
        summary="Get room occupancy statistics",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    )
    @action(detail=False, methods=["get"], url_path="stats/occupancy")
    def occupancy_stats(self, request):
        hotel = get_user_hotel(request.user)
        if not hotel:
            return self._error_response("No hotel associated with user", status=404)

        rooms = Room.objects.filter(hotel=hotel)
        total_rooms = rooms.count()
        occupied_rooms = rooms.filter(status=RoomStatus.OCCUPIED).count()
        available_rooms = rooms.filter(status=RoomStatus.AVAILABLE).count()
        
        occupancy_rate = (occupied_rooms / total_rooms * 100) if total_rooms > 0 else 0

        data = {
            "total_rooms": total_rooms,
            "occupied_rooms": occupied_rooms,
            "available_rooms": available_rooms,
            "occupancy_rate": round(occupancy_rate, 2)
        }

        return self._format_response(
            Response(data),
            action="retrieve",
            message="Occupancy statistics retrieved successfully"
        )

    @extend_schema(
        summary="Get room availability for date range",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Room Management"]
    )
    @action(detail=False, methods=["get"], url_path="availability")
    def availability(self, request):
        hotel = get_user_hotel(request.user)
        if not hotel:
            return self._error_response("No hotel associated with user", status=404)

        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")
        if not start_date or not end_date:
            return self._error_response(
                "start_date and end_date query params are required",
                status=400
            )

        rooms = Room.objects.filter(hotel=hotel)
        data = []
        for room in rooms:
            has_conflict = RoomBooking.objects.filter(
                room=room,
                check_in_date__lt=end_date,
                check_out_date__gt=start_date,
            ).exclude(status=BookingStatus.CANCELLED).exists()
            data.append(
                {
                    "room_id": str(room.id),
                    "date": start_date,
                    "is_available": not has_conflict,
                }
            )

        return self._format_response(
            Response(data),
            action="list",
            message="Room availability retrieved successfully"
        )


@extend_schema_view(
    list=extend_schema(
        summary="List all bookings",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Booking Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve booking details",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Booking Management"]
    ),
    create=extend_schema(
        summary="Create a booking",
        request=RoomBookingSerializer,
        responses={201: StandardizedResponseSerializer},
        tags=["Hotel - Booking Management"]
    ),
    update=extend_schema(
        summary="Update a booking",
        request=RoomBookingSerializer,
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Booking Management"]
    ),
)
class RoomBookingViewSet(StandardizedModelViewSet):
    queryset = RoomBooking.objects.all()
    serializer_class = RoomBookingSerializer
    permission_classes = [IsInitiator("CONFIGURATION")]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [IsViewer("CONFIGURATION")()]
        return [IsInitiator("CONFIGURATION")()]

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)
        if hotel:
            return RoomBooking.objects.filter(
                room__hotel=hotel
            ).select_related("room", "room__hotel")
        return RoomBooking.objects.none()

    @extend_schema(
        summary="Create booking with folio",
        description="Create a booking and automatically generate a folio with room charge",
        request=CreateBookingWithFolioSerializer,
        responses={201: StandardizedResponseSerializer},
        tags=["Hotel - Booking Management"]
    )
    @action(detail=False, methods=["post"], url_path="create-with-folio")
    def create_with_folio(self, request):
        serializer = CreateBookingWithFolioSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                # Get room
                room = Room.objects.get(id=serializer.validated_data["room_id"])
                hotel = get_user_hotel(request.user)
                if not hotel or room.hotel_id != hotel.id:
                    return self._error_response(
                        "Room does not belong to your hotel",
                        status=403
                    )

                overlap_exists = RoomBooking.objects.filter(
                    room=room,
                    check_in_date__lt=serializer.validated_data["check_out_date"],
                    check_out_date__gt=serializer.validated_data["check_in_date"],
                ).exclude(status=BookingStatus.CANCELLED).exists()
                if overlap_exists:
                    return self._error_response(
                        "Room already has an overlapping booking for selected dates.",
                        status=400
                    )
                
                # Create booking
                booking = RoomBooking.objects.create(
                    room=room,
                    guest_name=serializer.validated_data["guest_name"],
                    guest_email=serializer.validated_data["guest_email"],
                    guest_phone=serializer.validated_data.get("guest_phone", ""),
                    check_in_date=serializer.validated_data["check_in_date"],
                    check_out_date=serializer.validated_data["check_out_date"],
                    number_of_guests=serializer.validated_data["number_of_guests"],
                    special_requests=serializer.validated_data.get("special_requests", ""),
                    status=BookingStatus.CONFIRMED,
                    created_by=request.user
                )
                
                # Create folio
                folio = GuestFolio.objects.create(
                    booking=booking,
                    guest_name=booking.guest_name,
                    room_number=room.room_number,
                    check_in_date=booking.check_in_date,
                    check_out_date=booking.check_out_date
                )
                
                # Add room charge
                nights = booking.calculate_nights()
                FolioCharge.objects.create(
                    folio=folio,
                    category="ROOM_REVENUE",
                    description=f"Room {room.room_number} - {nights} night(s)",
                    amount=booking.total_amount,
                    created_by=request.user
                )
                
                # Update room status
                today = timezone.now().date()
                if booking.check_in_date <= today < booking.check_out_date:
                    room.status = RoomStatus.OCCUPIED
                    room.save(update_fields=["status"])

                return self._format_response(
                    Response({
                        "booking_id": booking.id,
                        "folio_id": folio.id,
                        "total_amount": str(booking.total_amount)
                    }),
                    action="create",
                    message="Booking and folio created successfully"
                )

        except Room.DoesNotExist:
            return self._error_response("Room not found", status=404)
        except Exception as e:
            return self._error_response(str(e), status=500)

    @extend_schema(
        summary="Cancel a booking",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Booking Management"]
    )
    @action(detail=True, methods=["patch"], url_path="cancel")
    def cancel_booking(self, request, pk=None):
        booking = self.get_object()
        
        if booking.status == BookingStatus.CANCELLED:
            return self._error_response("Booking is already cancelled", status=400)
        
        booking.status = BookingStatus.CANCELLED
        booking.save()
        
        # Update room status if not checked in yet
        if booking.room.status == RoomStatus.OCCUPIED:
            booking.room.status = RoomStatus.AVAILABLE
            booking.room.save()

        return self._format_response(
            Response(RoomBookingSerializer(booking).data),
            action="update",
            message="Booking cancelled successfully"
        )


@extend_schema_view(
    list=extend_schema(
        summary="List all guest folios",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Billing Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve folio details",
        responses={200: StandardizedResponseSerializer},
        tags=["Hotel - Billing Management"]
    ),
)
class GuestFolioViewSet(StandardizedResponseMixin,
                        mixins.ListModelMixin,
                        mixins.RetrieveModelMixin):
    queryset = GuestFolio.objects.all()
    serializer_class = GuestFolioSerializer
    permission_classes = [IsViewer("CONFIGURATION")]

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)
        if hotel:
            return GuestFolio.objects.filter(
                booking__room__hotel=hotel
            ).prefetch_related("charges", "payments")
        return GuestFolio.objects.none()

    @action(detail=False, methods=["get"], url_path=r"booking/(?P<booking_id>[^/.]+)")
    def booking(self, request, booking_id=None):
        folio = get_object_or_404(self.get_queryset(), booking_id=booking_id)
        serializer = self.get_serializer(folio)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="stats")
    def stats(self, request):
        hotel = get_user_hotel(request.user)
        if not hotel:
            return Response(
                {"detail": "No hotel associated with user"},
                status=status.HTTP_404_NOT_FOUND
            )

        today = timezone.now().date()
        month_start = today.replace(day=1)

        revenue_today = FolioPayment.objects.filter(
            folio__booking__room__hotel=hotel,
            payment_date__date=today,
        ).aggregate(total=Sum("amount"))["total"] or 0

        revenue_month = FolioPayment.objects.filter(
            folio__booking__room__hotel=hotel,
            payment_date__date__gte=month_start,
            payment_date__date__lte=today,
        ).aggregate(total=Sum("amount"))["total"] or 0

        pending_payments = GuestFolio.objects.filter(
            booking__room__hotel=hotel
        ).exclude(payment_status="PAID").count()

        data = {
            "total_revenue_today": float(revenue_today),
            "total_revenue_month": float(revenue_month),
            "pending_payments": pending_payments,
            "average_daily_rate": float(revenue_month / today.day if today.day else 0),
        }
        return Response(data)

    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        folio = self.get_object()
        lines = [
            "Guest Folio Statement",
            f"Folio ID: {folio.id}",
            f"Guest: {folio.guest_name}",
            f"Room: {folio.room_number}",
            f"Stay: {folio.check_in_date} to {folio.check_out_date}",
            f"Subtotal: {folio.subtotal}",
            f"Tax: {folio.tax}",
            f"Service Charge: {folio.service_charge}",
            f"Total: {folio.total}",
            f"Payment Status: {folio.payment_status}",
        ]
        content = "\n".join(lines).encode("utf-8")
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="folio-{folio.id}.pdf"'
        return response


@extend_schema_view(
    create=extend_schema(
        summary="Add charge to folio",
        request=FolioChargeSerializer,
        responses={201: StandardizedResponseSerializer},
        tags=["Hotel - Billing Management"]
    ),
)
class FolioChargeViewSet(StandardizedResponseMixin,
                         mixins.CreateModelMixin,
                         mixins.DestroyModelMixin):
    queryset = FolioCharge.objects.all()
    serializer_class = FolioChargeSerializer
    permission_classes = [IsInitiator("CONFIGURATION")]

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)
        if hotel:
            return FolioCharge.objects.filter(
                folio__booking__room__hotel=hotel
            )
        return FolioCharge.objects.none()


@extend_schema_view(
    create=extend_schema(
        summary="Process payment for folio",
        request=FolioPaymentSerializer,
        responses={201: StandardizedResponseSerializer},
        tags=["Hotel - Billing Management"]
    ),
)
class FolioPaymentViewSet(StandardizedResponseMixin,
                          mixins.CreateModelMixin,
                          mixins.ListModelMixin):
    queryset = FolioPayment.objects.all()
    serializer_class = FolioPaymentSerializer
    permission_classes = [IsInitiator("CONFIGURATION")]

    def get_permissions(self):
        if self.action in ["list", "folio"]:
            return [IsViewer("CONFIGURATION")()]
        return [IsInitiator("CONFIGURATION")()]

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)
        if hotel:
            queryset = FolioPayment.objects.filter(
                folio__booking__room__hotel=hotel
            )
            folio_id = self.request.query_params.get("folio_id")
            if folio_id:
                queryset = queryset.filter(folio_id=folio_id)
            return queryset
        return FolioPayment.objects.none()

    @action(detail=False, methods=["get"], url_path=r"folio/(?P<folio_id>[^/.]+)")
    def folio(self, request, folio_id=None):
        queryset = self.get_queryset().filter(folio_id=folio_id)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
