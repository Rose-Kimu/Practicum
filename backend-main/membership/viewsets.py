from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.db.models import Prefetch
from rest_framework import mixins
from system_configuration.shemas import StandardizedResponseSerializer
from system_configuration.utils import StandardResultsSetPagination
from users.permissions import IsApprover, IsInitiator, IsViewer
from users.utils import get_user_hotel
from .serializers import (
    AddMembershipSerializer, AttendanceCreateSerializer, AttendanceSerializer, MemberSerializer,
    MembershipDetailSerializer,
    NewJoinerSerializer, PackageSerializer,
    PackageReviewSerializer
)
from django.utils import timezone
from rest_framework.decorators import action
from .models import Attendance, Member, Membership, Package
from .enums import PackageStatus
from rest_framework.response import Response
from system_configuration.viewsets import (
    StandardizedModelViewSet, StandardizedResponseMixin
)
from rest_framework import status
from drf_spectacular.utils import (
    extend_schema, extend_schema_view
)


@extend_schema_view(
    list=extend_schema(
        summary="List all packages",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Package Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve package details",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Package Management"]
    ),
    create=extend_schema(
        summary="Create a package",
        request=PackageSerializer,
        responses={201: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Package Management"]
    ),
    update=extend_schema(
        summary="Update a package",
        request=PackageSerializer,
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Package Management"]
    ),
    partial_update=extend_schema(
        summary="Partially update a package",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Package Management"]
    ),
    change_status=extend_schema(
        summary="Validate / approve a package",
        description="Updates the package's status and assigns "
                    "the user who performs the validation.",
        request=PackageReviewSerializer,
        responses={
            200: StandardizedResponseSerializer,
            400: StandardizedResponseSerializer,
        },
        tags=["Admin - Package Management"]
    ),
)
class PackageViewSet(StandardizedModelViewSet):
    queryset = Package.objects.all()
    serializer_class = PackageSerializer
    permission_classes = [IsInitiator("MEMBERSHIP")()]

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsViewer("MEMBERSHIP")()]
        elif self.action in ['create', 'update', 'partial_update']:
            return [IsInitiator("MEMBERSHIP")()]
        elif self.action == 'change_status':
            return [IsApprover("MEMBERSHIP")()]
        else:
            return [IsInitiator("MEMBERSHIP")()]

    def update(self, request, *args, **kwargs):
        """
        Update a facility. Resets the approval status to `PENDING_REVIEW`.
        """
        return self._save_with_review_reset(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """
        Partially update a facility. Resets the approval status to `PENDING_REVIEW`.
        """
        return self._save_with_review_reset(request, *args, **kwargs)

    def _save_with_review_reset(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(status=PackageStatus.PENDING_REVIEW)
        return self._format_response(Response(serializer.data), "update")

    @action(detail=True, methods=["patch"], url_path="change-status")
    def change_status(self, request, *args, **kwargs):
        package = self.get_object()

        serializer = PackageReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data["status"]
        current_status = package.status
        # 0. Idempotency guard
        if current_status == new_status:
            return Response(
                {
                    "message": f"Package already in '{
                        PackageStatus(new_status).label}' state.",
                    "status": f'{
                        PackageStatus(new_status).label}',
                },
                status=status.HTTP_200_OK,
            )

        # 1. Validate logical transition
        if not package.can_change_status_to(new_status):
            return self._error_response(
                f"Cannot change status from '{
                    PackageStatus(current_status).label}' to '{
                    PackageStatus(new_status).label}'.",
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 1. Validate logical transition
        if not package.can_change_status_to(new_status):
            return self._error_response(
                f"Cannot change status from '{
                    PackageStatus(current_status).label}' to '{
                    PackageStatus(new_status).label}'.",
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Apply side effects
        if new_status in (PackageStatus.ACTIVE, PackageStatus.EXPIRED):
            package.approved_by = request.user
            package.approved_at = timezone.now()
        else:
            package.approved_by = None
            package.approved_at = None
        # 3. Persist changes
        package.status = new_status
        package.save(update_fields=[
            "status",
            "approved_by",
            "approved_at",
        ])

        return self._format_response(Response(
            {
                "message": f"Status changed from '{
                    PackageStatus(current_status).label}' to '{
                    PackageStatus(new_status).label}'.",
            },
            status=status.HTTP_200_OK,
        ), action="review", message=f"Status changed from '{
            PackageStatus(current_status).label}' to '{
            PackageStatus(new_status).label}'."
        )


@extend_schema_view(
    list=extend_schema(
        summary="List all memberships",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Membership Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve membership details",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Membership Management"]
    ),
    create=extend_schema(
        summary="Create a membership",
        request=AddMembershipSerializer,
        responses={201: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Membership Management"]
    ),
    update=extend_schema(
        summary="Update a membership",
        request=AddMembershipSerializer,
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Membership Management"]
    ),
    partial_update=extend_schema(
        summary="Partially update membership",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Membership Management"]
    ),
)
class MembershipViewSet(StandardizedModelViewSet):
    queryset = Membership.objects.all()
    serializer_class = AddMembershipSerializer
    permission_classes = [IsInitiator("MEMBERSHIP")]
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', "join"]:
            return [IsInitiator("MEMBERSHIP")()]
        elif self.action in ['list', 'retrieve']:
            return [IsViewer("MEMBERSHIP")()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "join":
            return NewJoinerSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return AddMembershipSerializer
        if self.action in ['list', 'retrieve']:
            return MembershipDetailSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)

        return (
            Membership.objects
            .filter(member__hotel=hotel)
            .select_related('member', 'assigned_package')
        )

    @extend_schema(
        summary="Create a new member",
        description="Creates a new member record with the provided details.",
        request=NewJoinerSerializer,
        responses={
            200: StandardizedResponseSerializer,
            400: StandardizedResponseSerializer,
        },
        tags=["Admin - Membership Management"],
    )
    @action(detail=False, methods=["post"], url_path="join")
    def join(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        # Validate serializer safely
        if not serializer.is_valid():
            return Response(
                {"success": False,
                 "message": "Error occured during member creation.",
                    "errors": serializer.errors, "data": None
                 },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Wrap save in atomic transaction
            with transaction.atomic():
                membership = serializer.save()

            # Safely fetch full member data
            member = get_object_or_404(Member, id=membership.id)

            return self._format_response(
                response=Response(MemberSerializer(member).data),
                message="New Member created successfully.",
                action="create"
            )

        except IntegrityError as e:
            return Response(
                {"success": False, "message": "Database error occurred.",
                    "errors": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        except Exception as e:
            return Response(
                {"success": False, "message": "An unexpected error occurred.",
                    "errors": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


@extend_schema_view(
    list=extend_schema(
        summary="List all members",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Members Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve member details",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Members Management"]
    ),
)
class MembersViewset(StandardizedResponseMixin,
                     mixins.ListModelMixin,
                     mixins.RetrieveModelMixin):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    permission_classes = [IsViewer("MEMBERSHIP")()]

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsViewer("MEMBERSHIP")()]
        return super().get_permissions()

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)

        return (
            Member.objects
            .filter(hotel=hotel)
            .prefetch_related(
                Prefetch(
                    'memberships',
                    queryset=Membership.objects.select_related(
                        'assigned_package')
                )
            )
        )


@extend_schema_view(
    list=extend_schema(
        summary="List all Attendances",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Attendance Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve attendance details",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Attendance Management"]
    ),
    create=extend_schema(
        summary="Create an attendance record",
        request=AttendanceCreateSerializer,
        responses={201: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Attendance Management"]
    ),
    exit_facility=extend_schema(
        summary="Exit facility",
        responses={201: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Attendance Management"]
    )
)
class AttendanceViewSet(StandardizedResponseMixin,
                        mixins.ListModelMixin,
                        mixins.RetrieveModelMixin,
                        mixins.CreateModelMixin,):
    queryset = Attendance.objects.all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsInitiator("MEMBERSHIP")]

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsViewer("MEMBERSHIP")()]
        elif self.action in ['create', 'update', 'partial_update',
                             "exit_facility"]:
            return [IsInitiator("MEMBERSHIP")()]
        return super().get_permissions()

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)

        return (
            Attendance.objects
            .filter(membership__member__hotel=hotel)
            .select_related('membership', 'facility', 'staff_on_duty')
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return AttendanceCreateSerializer
        else:
            return AttendanceSerializer

    @action(detail=True, methods=["post"], url_path="exit-facility")
    def exit_facility(self, request, *args, **kwargs):
        attendance = self.get_object()

        if attendance.exit_time is not None:
            return Response(
                {"message": "Attendance has already been marked as exited."},
                status=status.HTTP_409_CONFLICT,
            )

        attendance.exit_time = timezone.now()
        attendance.save(update_fields=["exit_time"])

        return Response(
            {
                "exit_time": attendance.exit_time,
            },
            status=status.HTTP_200_OK,
        )
