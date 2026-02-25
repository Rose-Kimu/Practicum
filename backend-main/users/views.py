from drf_spectacular.utils import extend_schema
from django.contrib.auth.models import Group
import logging
from membership.enums import PackageCategory, PackageStatus
from system_configuration.api_response import standardized_response
from system_configuration.enums import ApprovalStatus
from users.permissions import IsInitiator, IsViewer
from users.utils import get_tokens_for_user, get_user_and_position_groups, get_user_hotel
from users.serializers import (HotelSerializer, LoginRequestSerializer,
                               LoginResponseSerializer,
                               LogoutRequestSerializer, ProfileSerializer, StaffCreateSerializer)
from users.registration_serializers import RegisterSerializer, RegisterResponseSerializer
from users.models import UserModel
from rest_framework.views import APIView
from rest_framework.generics import RetrieveAPIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.contrib.auth import authenticate
from users.enums import GenderEnums, UserStatusEnums, WeekdaysEnums
from rest_framework.generics import CreateAPIView, GenericAPIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import OpenApiResponse


logger = logging.getLogger(__name__)


@extend_schema(
    summary="Create a new user",
    tags=["Admin - Staff Management"],
    description="""
    Allows an admin to create a new user.

    Required fields and structure are defined by the `UserCreateSerializer`. 
    Typically includes email, password, roles, and profile-related fields.

    Only accessible by authenticated admin users.
    """,
    responses={
        201: StaffCreateSerializer,
        400: {"type": "object", "properties": {"detail": {"type": "string"}}},
    }
)
class UserCreateView(CreateAPIView):
    queryset = UserModel.objects.all()
    serializer_class = StaffCreateSerializer
    permission_classes = [IsInitiator("CONFIGURATION")]

    def post(self, request, *args, **kwargs):
        clean_data = {
            k: v
            for k, v in request.data.items()
            if v not in ("", None, [], {})
        }
        serializer = StaffCreateSerializer(
            data=clean_data,
            context={"request": request}
        )

        if serializer.is_valid():
            user = serializer.save()
            return standardized_response(
                data={"user_id": user.id},
                message="Staff created successfully",
                status=201
            )
        return standardized_response(
            errors=serializer.errors,
            message="Validation failed",
            status=400
        )


@extend_schema(
    summary="Get user-related enums",
    tags=["Users Enums"],
    description=f"""
    Returns predefined enum values used across the application.

    Includes:
    - `UserStatusEnums`: e.g. {UserStatusEnums.values}
    - `GenderEnums`: e.g. {GenderEnums.values}

    Useful for populating dropdowns or client-side validations.
    """
)
class GetEnums(GenericAPIView):
    permission_classes = [
        IsViewer("CONFIGURATION"),
    ]

    def get(self, request, *args, **kwargs):
        from rooms.enums import (
            RoomStatus, RoomType, BookingStatus,
            PaymentStatus, ChargeCategory, PaymentMethod
        )

        data = {
            "UserStatusEnums": UserStatusEnums.as_list(),
            "GenderEnums": GenderEnums.as_list(),
            "weekdays": WeekdaysEnums.as_list(),
            "ApprovalStatus": ApprovalStatus.as_list(),
            "PackageStatus": PackageStatus.as_list(),
            "PackageCategory": PackageCategory.as_list(),
            "RoomStatus": RoomStatus.as_list(),
            "RoomType": RoomType.as_list(),
            "BookingStatus": BookingStatus.as_list(),
            "PaymentStatus": PaymentStatus.as_list(),
            "ChargeCategory": ChargeCategory.as_list(),
            "PaymentMethod": PaymentMethod.as_list(),
        }
        return Response(data, status=status.HTTP_200_OK)


class GroupListView(APIView):
    """
    Returns a list of all available user groups.
    """
    permission_classes = [IsViewer("CONFIGURATION")]

    @extend_schema(
        summary="List all available groups",
        description="Returns a list of all group names defined in the system.",
        responses={200: list[str]},
        tags=["Users"]
    )
    def get(self, request):
        group_names = Group.objects.values_list('name', flat=True)
        return Response(group_names)


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Login user and return JWT tokens",
        request=LoginRequestSerializer,
        responses={
            200: LoginResponseSerializer,
            400: OpenApiResponse(description="Missing or invalid email/password."),
            401: OpenApiResponse(description="Email not verified."),
            403: OpenApiResponse(description="Account not active."),
        },
        tags=["Authentication"]
    )
    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].lower()
        password = serializer.validated_data["password"]

        user = authenticate(username=email, password=password)

        if user is None:
            logger.warning("Authentication failed for email: %s", email)
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.status != UserStatusEnums.ACTIVE.value:
            return Response(
                {"detail": "Account is not active."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.email_is_verified:
            return Response(
                {"detail": "Email not verified. Check your inbox for a verification link."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = get_tokens_for_user(user)
        profile_data = ProfileSerializer(
            getattr(user, "profile", None)).data
        groups = get_user_and_position_groups(user)

        response_data = {
            **tokens,
            "profile": profile_data,
            "groups": groups
        }

        response_serializer = LoginResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    summary="Logout user by blacklisting the provided refresh token",
    description="Invalidates the provided refresh token, effectively logging out the user.",
    request=LogoutRequestSerializer,
    responses={
        200: OpenApiResponse(description="Successfully logged out."),
        400: OpenApiResponse(description="Invalid or missing refresh token."),
    },
    tags=["Authentication"]
)
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        refresh_token = serializer.validated_data["refresh_token"]

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()

            logger.info(f"User {request.user} successfully logged out.")
            return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                f"Logout failed for user {request.user}: {str(e)}", exc_info=True)
            return Response(
                {"detail": "Logout failed. Invalid or missing refresh token."},
                status=status.HTTP_400_BAD_REQUEST
            )


@extend_schema(
    summary="Get authenticated user's hotel",
    description="Returns the hotel associated with the currently logged-in user.",
    responses={
        200: HotelSerializer,
        404: OpenApiResponse(description="Hotel not found.")
    },
    tags=["Hotels"]
)
class MyHotelView(RetrieveAPIView):
    """
    API endpoint to retrieve the current user's hotel.
    No ID is required in the URL.
    """
    serializer_class = HotelSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        hotel = get_user_hotel(self.request.user)
        if not hotel:
            from rest_framework.exceptions import NotFound
            raise NotFound("No hotel associated with this user.")
        return hotel


@extend_schema(
    summary="Register a new user",
    description="Create a new user account with email and password.",
    request=RegisterSerializer,
    responses={
        201: RegisterResponseSerializer,
        400: OpenApiResponse(description="Validation errors.")
    },
    tags=["Authentication"]
)
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {"detail": "Validation failed.", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = serializer.save()
        
        response_data = {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "message": "Registration successful! You can now login."
        }
        
        return Response(response_data, status=status.HTTP_201_CREATED)
