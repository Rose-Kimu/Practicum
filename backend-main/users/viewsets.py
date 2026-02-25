
from rest_framework import viewsets, status, mixins
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db import transaction
from django.db.models import Q
from system_configuration.enums import ApprovalStatus
from system_configuration.shemas import StandardizedResponseSerializer
from system_configuration.viewsets import StandardizedModelViewSet, StandardizedResponseMixin
from users.permissions import IsApprover, IsInitiator, IsViewer
from users.serializers import (
    HotelSerializer, PositionSerializer,
    FacilityReviewSerializer,
    FacilitySerializer, StaffDetailSerializer, FacilityStaffFeedbackSerializer)
from users.utils import get_user_hotel
from .models import Facility, Hotel, Position, UserModel, StaffSchedule, FacilityStaffFeedback
from django.utils import timezone


from drf_spectacular.utils import (
    extend_schema, extend_schema_view,
    OpenApiResponse, OpenApiExample
)


@extend_schema(
    tags=["Positions"],
    description="""APIs related to managing positions within a hotel configuration system."""
)
class PositionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet
):
    """
    ViewSet for managing positions within a hotel configuration system.

    Provides endpoints to:
    - List all positions (for the user's assigned hotel).
    - Retrieve details of a specific position.
    - Create a new position (either draft or submitted for review).
    - Update a position (resets status to pending review).
    - Review a submitted position (approve or reject).

    Permissions vary by action:
    - View (`list`, `retrieve`): CONFIGURATION_VIEWER (or higher)
    - Create/Update: CONFIGURATION_INITIATOR
    - Review: CONFIGURATION_APPROVER
    """

    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    permission_classes = [IsInitiator("CONFIGURATION")]

    def get_permissions(self):
        """
        Assigns role-based permissions based on the request action.
        """
        if self.action in ["create", "partial_update", "update"]:
            return [IsInitiator("CONFIGURATION")()]
        elif self.action == "review":
            return [IsApprover("CONFIGURATION")()]
        elif self.action in ["list", "retrieve"]:
            return [IsViewer("CONFIGURATION")()]
        return [IsInitiator("CONFIGURATION")()]

    def get_queryset(self):
        """
        Returns positions filtered by the hotel of the current user's profile.
        """
        if self.action in ["list", "retrieve",  "review"]:
            user = self.request.user
            profile = getattr(user, "profile", None)
            position = getattr(profile, "position", None)
            hotel = getattr(position, "hotel", None)
            if hotel:
                return Position.objects.filter(hotel=hotel)
            return Position.objects.none()
        else:
            return super().get_queryset()

    def perform_create(self, serializer):
        """
        Saves a new position with relevant metadata and approval status.
        If `submit=true` is provided in the request data, the position is submitted for review.
        Otherwise, it's saved as a draft.
        """
        user = self.request.user
        submit = self.request.data.get("submit", False)
        serializer.save(
            created_by=user,
            status=ApprovalStatus.PENDING_REVIEW if submit else ApprovalStatus.DRAFT,
            submitted_by=user if submit else None,
        )

    def perform_update(self, serializer):
        """
        Updates an existing position and resets its status to 'PENDING_REVIEW'.
        """
        serializer.save(status=ApprovalStatus.PENDING_REVIEW)

    @extend_schema(
        summary="Review a position (approve or reject)",
        description="Allows an approver to review a submitted position. "
                    "The action must be either 'approve' or 'reject'.",
        request={
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["approve", "reject"],
                    "description": "The review action to perform.",
                }
            },
            "required": ["action"],
        },
        responses={
            200: OpenApiResponse(description="Position successfully approved or rejected."),
            400: OpenApiResponse(description="Invalid review action."),
        },
        examples=[
            OpenApiExample(
                "Approve Example",
                value={"action": "approve"},
                request_only=True,
            ),
            OpenApiExample(
                "Reject Example",
                value={"action": "reject"},
                request_only=True,
            ),
        ]
    )
    @action(detail=True, methods=["patch"], url_path="review")
    def review(self, request, *args, **kwargs):
        """
        POST /positions/{id}/review/

        Allows an approver to either approve or reject a submitted position.
        """
        position = self.get_object()
        action = request.data.get("action")

        if action not in ["approve", "reject"]:
            return Response(
                {"detail": "Invalid action. Use 'approve' or 'reject'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if action == "approve":
            position.status = ApprovalStatus.APPROVED
            position.approved_by = request.user
            position.approved_at = timezone.now()
        else:
            position.status = ApprovalStatus.REJECTED

        position.save()
        return Response(
            {"detail": f"Position {action}d successfully."},
            status=status.HTTP_200_OK,
        )

    @extend_schema(summary="List all positions")
    def list(self, request, *args, **kwargs):
        """
        Returns a list of all positions the user can access (hotel-scoped).
        """
        return super().list(request, *args, **kwargs)

    @extend_schema(summary="Retrieve a single position by ID")
    def retrieve(self, request, *args, **kwargs):
        """
        Returns details of a specific position.
        """
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(summary="Create a new position (draft or submit)")
    def create(self, request, *args, **kwargs):
        """
        Creates a new position. If `submit=true` is passed, it will be submitted for review.
        Otherwise, it will be saved as a draft.
        """
        return super().create(request, *args, **kwargs)

    @extend_schema(summary="Update a position (full update)")
    def update(self, request, *args, **kwargs):
        """
        Fully updates a position and resets status to pending review.
        """
        return super().update(request, *args, **kwargs)

    @extend_schema(summary="Partially update a position")
    def partial_update(self, request, *args, **kwargs):
        """
        Partially updates a position and resets status to pending review.
        """
        return super().partial_update(request, *args, **kwargs)


@extend_schema_view(
    list=extend_schema(
        summary="List all facilities",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Facility Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve facility details",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Facility Management"]
    ),
    create=extend_schema(
        summary="Create a facility",
        request=FacilitySerializer,
        responses={201: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Facility Management"]
    ),
    update=extend_schema(
        summary="Update a facility",
        request=FacilitySerializer,
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Facility Management"]
    ),
    partial_update=extend_schema(
        summary="Partially update a facility",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Facility Management"]
    ),
    change_status=extend_schema(
        summary="Validate / approve a facility",
        description="Updates the facility’s status and assigns "
                    "the user who performs the validation.",
        request=FacilityReviewSerializer,
        responses={
            200: StandardizedResponseSerializer,
            400: StandardizedResponseSerializer,
        },
        tags=["Admin - Facility Management"]
    ),
)
class FacilityViewSet(StandardizedModelViewSet):
    """
    ViewSet for managing hotel facilities with approval workflow.
    """
    serializer_class = FacilitySerializer
    queryset = Facility.objects.all()

    def get_permissions(self):
        if self.action in ["create", "partial_update",
                           "update", "add_peak_hour"]:
            return [IsInitiator("CONFIGURATION")()]
        elif self.action == "change_status":
            return [IsApprover("CONFIGURATION")()]
        elif self.action in ["list", "retrieve"]:
            return [IsViewer("CONFIGURATION")()]
        return [IsInitiator("CONFIGURATION")()]

    def get_queryset(self):
        user = self.request.user
        hotel = get_user_hotel(user)
        if hotel:
            return Facility.objects.filter(hotel=hotel)
        return Facility.objects.none()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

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
        serializer.save(status=ApprovalStatus.PENDING_REVIEW)
        return Response(serializer.data)

    @action(detail=True, methods=["patch"], url_path="change-status")
    def change_status(self, request, *args, **kwargs):
        facility = self.get_object()

        serializer = FacilityReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data["status"]
        current_status = facility.status

        # 0. Idempotency guard
        if current_status == new_status:
            return Response(
                {
                    "message": f"Facility already in '{
                        ApprovalStatus(new_status).label}' state.",
                    "status": f'{
                        ApprovalStatus(new_status).label}',
                },
                status=status.HTTP_200_OK,
            )

        # 1. Validate logical transition
        if not facility.can_change_status_to(new_status):
            return self._error_response(
                f"Cannot change status from '{
                    ApprovalStatus(current_status).label}' to '{
                    ApprovalStatus(new_status).label}'.",
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Apply side effects
        if new_status in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED):
            facility.approved_by = request.user
            facility.approved_at = timezone.now()
        else:
            facility.approved_by = None
            facility.approved_at = None

        # 3. Persist changes
        facility.status = new_status
        facility.save(update_fields=[
            "status",
            "approved_by",
            "approved_at",
        ])

        return self._format_response(Response(
            {
                "message": f"Status changed from '{
                    ApprovalStatus(current_status).label}' to '{
                    ApprovalStatus(new_status).label}'.",
            },
            status=status.HTTP_200_OK,
        ), action="review", message=f"Status changed from '{
            ApprovalStatus(current_status).label}' to '{
            ApprovalStatus(new_status).label}'."
        )


@extend_schema(
    tags=["Hotels"],
    description="APIs for retrieving and updating hotel details."
)
class HotelViewSet(
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet
):
    """
    ViewSet to retrieve and update hotel details.

    Actions:
    - `retrieve`: Get hotel details for the logged-in user.
    - `update`: Propose changes (name, logo, description).
    - `approve`: Approve or reject changes.

    Permissions:
    - Viewer can retrieve.
    - Initiator can propose update.
    - Approver can approve/reject.
    """

    queryset = Hotel.objects.all()
    serializer_class = HotelSerializer

    def get_permissions(self):
        if self.action == "update":
            return [IsInitiator("CONFIGURATION")()]
        elif self.action == "approve":
            return [IsApprover("CONFIGURATION")()]
        return [IsViewer("CONFIGURATION")()]

    def get_queryset(self):
        user = self.request.user
        hotel = get_user_hotel(user)
        if hotel:
            return Hotel.objects.filter(pk=hotel.pk)
        return Hotel.objects.none()

    def get_object(self):
        queryset = self.get_queryset()
        obj = queryset.first()
        if not obj:
            from rest_framework.exceptions import NotFound
            raise NotFound("Hotel not found for the authenticated user.")
        return obj

    def get_hotel(self, request):
        return self.get_object()

    @extend_schema(
        summary="Retrieve hotel details",
        description="Get the hotel assigned to the authenticated user.",
        responses={200: HotelSerializer, 404: OpenApiResponse(
            description="Hotel not found.")},
        tags=["Hotels"],
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        summary="Propose changes to hotel",
        description="Update name, logo, or description. Changes go to pending review.",
        request=HotelSerializer,
        responses={200: HotelSerializer},
        tags=["Hotels"],
    )
    def update(self, request):
        hotel = self.get_hotel(request)
        serializer = HotelSerializer(hotel, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        serializer.save(
            status=ApprovalStatus.PENDING_REVIEW,
            submitted_by=request.user
        )
        return Response(HotelSerializer(hotel).data)

    @extend_schema(
        summary="Approve or reject hotel changes",
        request={
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["approve", "reject"],
                    "description": "Approval decision"
                }
            },
            "required": ["action"]
        },
        responses={200: HotelSerializer, 400: OpenApiResponse(
            description="Invalid action")},
        tags=["Hotels"],
        examples=[
            OpenApiExample("Approve", value={
                           "action": "approve"}, request_only=True),
            OpenApiExample("Reject", value={
                           "action": "reject"}, request_only=True),
        ]
    )
    @action(detail=False, methods=["post"])
    def approve(self, request):
        hotel = self.get_hotel(request)
        action = request.data.get("action")

        # Ensure hotel is awaiting approval
        if hotel.status != ApprovalStatus.PENDING_REVIEW:
            return Response(
                {"detail": "Hotel is not pending review."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if action not in ["approve", "reject"]:
            return Response(
                {"detail": "Action must be 'approve' or 'reject'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if action == "approve":
            hotel.status = ApprovalStatus.APPROVED
            hotel.approved_by = request.user
            hotel.approved_at = timezone.now()
        else:
            hotel.status = ApprovalStatus.REJECTED

        hotel.save()
        return Response(HotelSerializer(hotel).data)


@extend_schema_view(
    list=extend_schema(
        summary="List all employees",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Staff Management"]
    ),
    retrieve=extend_schema(
        summary="Retrieve Employee details",
        responses={200: StandardizedResponseSerializer,
                   400: StandardizedResponseSerializer,
                   404: StandardizedResponseSerializer,
                   500: StandardizedResponseSerializer, },
        tags=["Admin - Staff Management"]
    ),
)
class StaffDetailViewSet(StandardizedResponseMixin,
                         mixins.ListModelMixin,
                         mixins.RetrieveModelMixin,
                         mixins.UpdateModelMixin,
                         mixins.DestroyModelMixin):
    """
    ViewSet for managing staff details.
    """
    serializer_class = StaffDetailSerializer
    queryset = UserModel.objects.all()
    permission_classes = [IsViewer("CONFIGURATION")]

    def get_permissions(self):
        if self.action in ["partial_update", "update", "destroy"]:
            return [IsInitiator("CONFIGURATION")()]
        return [IsViewer("CONFIGURATION")()]

    def get_queryset(self):
        user = self.request.user
        hotel = get_user_hotel(user)
        if hotel:
            return UserModel.objects.filter(
                Q(profile__position__hotel=hotel) |
                Q(profile__facilities__hotel=hotel)
            ).select_related(
                'profile',
                'profile__position'
            ).prefetch_related(
                'profile__facilities'
            ).distinct()

        return UserModel.objects.none()

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        staff = self.get_object()
        payload = request.data

        user_data = payload.get("user", {})
        profile_data = payload.get("profile", {})
        schedules_data = payload.get("schedules", None)

        for field in ["first_name", "last_name", "email"]:
            if field in user_data and user_data[field] is not None:
                setattr(staff, field, user_data[field])
        if user_data.get("password"):
            staff.set_password(user_data["password"])
        staff.save()

        profile = getattr(staff, "profile", None)
        if profile is not None:
            facilities = profile_data.pop("facilities", None)
            position_id = profile_data.pop("position_id", None)

            for field, value in profile_data.items():
                if hasattr(profile, field):
                    setattr(profile, field, value)
            if position_id:
                profile.position_id = position_id
            profile.save()

            if facilities is not None:
                profile.facilities.set(facilities)

        if schedules_data is not None:
            StaffSchedule.objects.filter(staff=staff).delete()
            for schedule in schedules_data:
                StaffSchedule.objects.create(
                    staff=staff,
                    day_of_week=schedule["day_of_week"],
                    shift_start=schedule["shift_start"],
                    shift_end=schedule["shift_end"],
                    created_by=request.user,
                    updated_by=request.user,
                )

        serializer = self.get_serializer(staff)
        return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Admin - Facility Management"],
    description="Staff feedback for gym/pool facilities."
)
class FacilityStaffFeedbackViewSet(StandardizedModelViewSet):
    serializer_class = FacilityStaffFeedbackSerializer
    queryset = FacilityStaffFeedback.objects.all()
    permission_classes = [IsViewer("CONFIGURATION")]

    def get_permissions(self):
        if self.action in ["create"]:
            return [IsInitiator("CONFIGURATION")()]
        return [IsViewer("CONFIGURATION")()]

    def get_queryset(self):
        hotel = get_user_hotel(self.request.user)
        queryset = FacilityStaffFeedback.objects.select_related(
            "facility", "staff"
        )
        if hotel:
            queryset = queryset.filter(facility__hotel=hotel)
            facility_id = self.request.query_params.get("facility_id")
            if facility_id:
                queryset = queryset.filter(facility_id=facility_id)
            return queryset
        return queryset.none()

    def perform_create(self, serializer):
        serializer.save(staff=self.request.user)
