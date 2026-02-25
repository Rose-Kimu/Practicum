from django.db.models import Sum, Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from .models import Room, RoomBooking, GuestFolio, FolioPayment
from .enums import RoomStatus, BookingStatus, PaymentStatus
from membership.models import Member, Membership


def get_dashboard_kpis(hotel):
    """Calculate dashboard KPIs for the hotel"""
    today = timezone.now().date()
    last_month_start = today - timedelta(days=30)
    previous_month_start = today - timedelta(days=60)
    
    # Total Revenue (current month)
    current_revenue = FolioPayment.objects.filter(
        folio__booking__room__hotel=hotel,
        payment_date__gte=last_month_start
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    # Previous month revenue
    previous_revenue = FolioPayment.objects.filter(
        folio__booking__room__hotel=hotel,
        payment_date__gte=previous_month_start,
        payment_date__lt=last_month_start
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    # Revenue change percentage
    revenue_change = 0
    if previous_revenue > 0:
        revenue_change = ((current_revenue - previous_revenue) / previous_revenue * 100)
    
    # Occupancy Rate
    total_rooms = Room.objects.filter(hotel=hotel).count()
    occupied_rooms = Room.objects.filter(
        hotel=hotel, status=RoomStatus.OCCUPIED
    ).count()
    occupancy_rate = (occupied_rooms / total_rooms * 100) if total_rooms > 0 else 0
    
    # Previous occupancy (simplified - using bookings)
    current_bookings = RoomBooking.objects.filter(
        room__hotel=hotel,
        check_in_date__lte=today,
        check_out_date__gte=today,
        status__in=[BookingStatus.CONFIRMED, BookingStatus.CHECKED_IN]
    ).count()
    
    previous_bookings = RoomBooking.objects.filter(
        room__hotel=hotel,
        check_in_date__lte=last_month_start,
        check_out_date__gte=last_month_start,
        status__in=[BookingStatus.CONFIRMED, BookingStatus.CHECKED_IN]
    ).count()
    
    occupancy_change = 0
    if previous_bookings > 0:
        occupancy_change = ((current_bookings - previous_bookings) / previous_bookings * 100)
    
    # Average Daily Rate (ADR)
    bookings_with_revenue = RoomBooking.objects.filter(
        room__hotel=hotel,
        created_at__gte=last_month_start,
        status__in=[BookingStatus.CONFIRMED, BookingStatus.CHECKED_IN, BookingStatus.CHECKED_OUT]
    )
    
    total_revenue_bookings = bookings_with_revenue.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    total_nights = sum([b.calculate_nights() for b in bookings_with_revenue])
    adr = (total_revenue_bookings / total_nights) if total_nights > 0 else Decimal('0')
    
    # Previous ADR (simplified)
    previous_bookings_revenue = RoomBooking.objects.filter(
        room__hotel=hotel,
        created_at__gte=previous_month_start,
        created_at__lt=last_month_start,
        status__in=[BookingStatus.CONFIRMED, BookingStatus.CHECKED_IN, BookingStatus.CHECKED_OUT]
    )
    
    previous_total_revenue = previous_bookings_revenue.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    previous_total_nights = sum([b.calculate_nights() for b in previous_bookings_revenue])
    previous_adr = (previous_total_revenue / previous_total_nights) if previous_total_nights > 0 else Decimal('0')
    
    adr_change = 0
    if previous_adr > 0:
        adr_change = ((adr - previous_adr) / previous_adr * 100)
    
    # Active Members
    active_members = Membership.objects.filter(
        member__hotel=hotel,
        membership_end__gte=today
    ).count()
    
    previous_active_members = Membership.objects.filter(
        member__hotel=hotel,
        membership_end__gte=last_month_start,
        membership_end__lt=today
    ).count()
    
    member_change = 0
    if previous_active_members > 0:
        member_change = ((active_members - previous_active_members) / previous_active_members * 100)
    
    return {
        "total_revenue": float(current_revenue),
        "revenue_change": round(float(revenue_change), 2),
        "occupancy_rate": round(occupancy_rate, 2),
        "occupancy_change": round(float(occupancy_change), 2),
        "average_daily_rate": float(adr),
        "adr_change": round(float(adr_change), 2),
        "active_members": active_members,
        "member_change": round(float(member_change), 2)
    }
