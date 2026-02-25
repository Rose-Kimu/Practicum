# core/views.py
from drf_spectacular.utils import (
    extend_schema
)
from system_configuration.api_response import standardized_response
from system_configuration.shemas import StandardizedResponseSerializer
from users.permissions import IsInitiator
from .serializers import (MemberSerializer, MembershipCreateSerializer,
                          MembershipSerializer, NewJoinerSerializer)
from rest_framework.views import APIView
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
from .models import Member, Membership, Attendance, Payment
from rest_framework.generics import CreateAPIView
from rest_framework import status


class VerifyMembership(APIView):
    def get(self, request, unique_id):
        try:
            member = Member.objects.get(unique_id=unique_id)
            active_membership = Membership.objects.filter(
                member=member,
                membership_end__gte=timezone.now().date()
            ).first()
            if active_membership:
                return Response({
                    "valid": True,
                    "name": f"{member.first_name} {member.last_name}",
                    "membership_type": active_membership.membership_type,
                    "end_date": active_membership.membership_end,
                    "last_updated": active_membership.last_updated
                })
            return Response({
                "valid": False,
                "name": f"{member.first_name} {member.last_name}",
                "message": "No active membership"
            })
        except Member.DoesNotExist:
            return Response({"error": "ID not found"}, status=404)


class LogAttendance(APIView):
    def post(self, request):
        try:
            member = Member.objects.get(unique_id=request.data['member_id'])
            active_membership = Membership.objects.filter(
                member=member,
                membership_end__gte=timezone.now().date()
            ).first()
            if not active_membership:
                return Response({"error": "No active membership"}, status=403)
            attendance = Attendance.objects.create(
                member=member,
                facility=request.data['facility'],
                entry_time=timezone.now()
            )
            if active_membership.visits_remaining is not None:
                active_membership.visits_remaining -= 1
                active_membership.save()  # Updates last_updated
            return Response({"success": True, "entry_time": attendance.entry_time})
        except Member.DoesNotExist:
            return Response({"error": "ID not found"}, status=404)


class ProcessPayment(APIView):
    def post(self, request):
        try:
            member = Member.objects.get(unique_id=request.data['member_id'])
            amount = request.data['amount']
            membership_type = request.data['membership_type']
            payment_method = request.data['payment_method']

            if payment_method == "Card":
                charge = stripe.Charge.create(
                    amount=int(amount * 100),
                    currency="usd",
                    source=request.data.get('stripe_token', 'tok_visa'),
                    description=f"{membership_type} for {member.unique_id}"
                )
                transaction_id = charge.id
            else:
                transaction_id = "CASH"

            Payment.objects.create(
                member=member,
                amount=amount,
                payment_method=payment_method,
                membership_type=membership_type,
                transaction_id=transaction_id
            )

            start_date = timezone.now().date()
            if membership_type == "Single":
                end_date = start_date
            elif membership_type == "Weekly":
                end_date = start_date + timedelta(days=7)
            else:
                end_date = start_date + timedelta(days=30)

            Membership.objects.create(
                member=member,
                membership_type=membership_type,
                membership_start=start_date,
                membership_end=end_date,
                visits_remaining=None
            )

            return Response({"success": True, "transaction_id": transaction_id})
        except Member.DoesNotExist:
            return Response({"error": "ID not found"}, status=404)


class AttendanceStats(APIView):
    def get(self, request):
        # Clean up attendance records older than 24 hours
        twenty_four_hours_ago = timezone.now() - timedelta(hours=24)
        old_attendances = Attendance.objects.filter(
            exit_time__isnull=True,
            entry_time__lt=twenty_four_hours_ago
        )
        for attendance in old_attendances:
            attendance.exit_time = attendance.entry_time + timedelta(hours=24)
            attendance.save()  # Updates last_updated

        # Calculate active counts
        active_pool = Attendance.objects.filter(
            facility="Pool", exit_time__isnull=True).count()
        active_gym = Attendance.objects.filter(
            facility="Gym", exit_time__isnull=True).count()
        return Response({
            "pool_current": active_pool,
            "gym_current": active_gym,
            "peak_hours": {"pool": "14:00-16:00", "gym": "18:00-20:00"}
        })


class ExitFacility(APIView):
    def post(self, request):
        try:
            member = Member.objects.get(unique_id=request.data['member_id'])
            facility = request.data['facility']
            # Find the most recent attendance record without an exit time
            attendance = Attendance.objects.filter(
                member=member,
                facility=facility,
                exit_time__isnull=True
            ).order_by('-entry_time').first()
            if not attendance:
                return Response({"error": "No active session found"},
                                status=404)
            attendance.exit_time = timezone.now()
            attendance.save()  # Updates last_updated
            return Response({"success": True,
                             "exit_time": attendance.exit_time})
        except Member.DoesNotExist:
            return Response({"error": "ID not found"}, status=404)


class MembershipHistory(APIView):
    def get(self, request, unique_id):
        try:
            member = Member.objects.get(unique_id=unique_id)
            memberships = Membership.objects.filter(
                member=member).order_by('-created_at')
            serializer = MembershipSerializer(memberships, many=True)
            return Response({
                "member": f"{member.first_name} {member.last_name}",
                "memberships": serializer.data
            })
        except Member.DoesNotExist:
            return Response({"error": "ID not found"}, status=404)


class MembershipCreateAPIView(APIView):
    serializer_class = MembershipCreateSerializer
    permission_classes = [IsInitiator("MEMBERSHIP")]
    queryset = Membership.objects.all()

    @extend_schema(
        summary="Create a new membership",
        description="Creates a new membership record with the provided details.",
        request=MembershipCreateSerializer,
        responses={
            200: StandardizedResponseSerializer,
            400: StandardizedResponseSerializer,
        },
        tags=["Admin - Membership Management"],
    )
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(
            data=request.data, context={"request": request})

        if serializer.is_valid():
            membership = serializer.save()
            return standardized_response(
                message="Membership created successfully.",
                data={"membership_id": membership.id},
                status=status.HTTP_201_CREATED
            )

        return standardized_response(
            message="Membership creation failed.",
            data={"errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )


class MAPIView(CreateAPIView):
    serializer_class = NewJoinerSerializer
    permission_classes = [IsInitiator("MEMBERSHIP")]

    def get_serializer_context(self):
        return {"request": self.request}

    @extend_schema(
        summary="Create a new member",
        description="Creates a new member record with the provided details.",
        request=MemberSerializer,
        responses={
            200: StandardizedResponseSerializer,
            400: StandardizedResponseSerializer,
        },
        tags=["Admin - Membership Management"],
    )
    def get(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)

        # Return full member data including memberships
        member = Member.objects.get(id=response.data["id"])
        return standardized_response(
            data=MemberSerializer(member).data,
            message="New Member created successfully.",
            status=status.HTTP_201_CREATED
        )
