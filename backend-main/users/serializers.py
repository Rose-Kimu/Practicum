

from .models import Hotel, StaffSchedule
from system_configuration.enums import ApprovalStatus
from .models import Facility, Position, Profile, FacilityStaffFeedback
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import serializers
from rest_framework.exceptions import ValidationError


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ("name",)
        read_only_fields = ("name",)


User = get_user_model()


class StaffUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "first_name", "last_name", "email", "password"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class PositionBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = ["id", "name"]


class ProfileSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(
        source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    facilities = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Facility.objects.all(), required=False
    )
    position = serializers.SerializerMethodField()
    position_id = serializers.PrimaryKeyRelatedField(
        queryset=Position.objects.all(),
        source="position",
        required=False,
        allow_null=True,
        write_only=True,
    )

    class Meta:
        model = Profile
        fields = [
            "first_name",
            "last_name",
            "email",
            "date_of_birth", "gender", "phone_number", "nationality",
            "residence_address", "contract_expiry_date", "joining_date",
            "position", "facilities", "photo_url"
            , "position_id"
        ]

    def get_position(self, obj):
        if obj.position:
            return PositionBasicSerializer(obj.position).data
        return None


class StaffScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffSchedule
        fields = ["day_of_week", "shift_start", "shift_end"]


class StaffCreateSerializer(serializers.Serializer):
    user = StaffUserSerializer()
    profile = ProfileSerializer()
    schedules = StaffScheduleSerializer(many=True, required=True)

    def _drop_empty(self, data):
        if isinstance(data, dict):
            return {
                k: self._drop_empty(v)
                for k, v in data.items()
                if v not in ("", None, [], {})
            }
        if isinstance(data, list):
            return [self._drop_empty(item) for item in data]
        return data

    def to_internal_value(self, data):
        data = self._drop_empty(data)
        return super().to_internal_value(data)

    def create(self, validated_data):
        request = self.context["request"]
        creator = request.user if request.user.is_authenticated else None

        # Extract nested components
        user_data = validated_data.pop("user")
        profile_data = validated_data.pop("profile")
        schedules_data = validated_data.pop("schedules", [])

        # 1. Create User
        user = StaffUserSerializer().create(user_data)

        # 2. Create Profile
        profile = Profile.objects.create(
            user=user,
            **{k: v for k, v in profile_data.items() if k != "facilities"}
        )

        # Add M2M facilities
        if "facilities" in profile_data:
            profile.facilities.set(profile_data["facilities"])

        # 3. Create Schedules
        for schedule in schedules_data:
            StaffSchedule.objects.create(
                staff=user,
                created_by=creator,
                updated_by=creator,
                **schedule
            )

        return user


class FacilityStaffFeedbackSerializer(serializers.ModelSerializer):
    staff_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = FacilityStaffFeedback
        fields = [
            "id",
            "facility",
            "staff",
            "staff_name",
            "rating",
            "comment",
            "submitted_at",
        ]
        read_only_fields = ["id", "staff", "staff_name", "submitted_at"]

    def get_staff_name(self, obj):
        full_name = f"{obj.staff.first_name} {obj.staff.last_name}".strip()
        return full_name or obj.staff.email

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value


class PositionSerializer(serializers.ModelSerializer):
    # Allow passing group names (slug_field="name")
    groups = serializers.SlugRelatedField(
        many=True,
        slug_field="name",
        queryset=Group.objects.all(),
        required=False,
    )

    status = serializers.ChoiceField(
        choices=ApprovalStatus.choices,
        read_only=True
    )
    created_by = serializers.StringRelatedField(read_only=True)
    submitted_by = serializers.StringRelatedField(read_only=True)
    approved_by = serializers.StringRelatedField(read_only=True)
    approved_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Position
        fields = [
            "id", "hotel", "name", "description", "groups",
            "status", "created_by", "submitted_by", "approved_by",
            "approved_at", "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "status", "created_by", "hotel",
            "submitted_by", "approved_by", "approved_at"
        ]

    def create(self, validated_data):
        request_user = self.context["request"].user

        # Extract hotel from submitting user's profile → position → hotel
        profile = getattr(request_user, "profile", None)
        user_position = getattr(profile, "position", None)
        hotel = getattr(user_position, "hotel", None)

        # Raise error if no hotel found
        if hotel is None:
            raise ValidationError(
                "Your account is not linked to any hotel. Hotel assignment is required.")

        # Extract groups
        groups = validated_data.pop("groups", [])

        # Inject creator and hotel
        validated_data["created_by"] = request_user
        validated_data["hotel"] = hotel
        validated_data["submitted_by"] = request_user  # Initially None

        # Create position
        position = Position.objects.create(**validated_data)

        # Assign groups
        if groups:
            position.groups.set(groups)

        return position

    def update(self, instance, validated_data):
        # Pop out groups if provided
        groups = validated_data.pop("groups", None)

        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Re-assign groups if set (even empty list to clear)
        if groups is not None:
            instance.groups.set(groups)

        return instance


class HotelSerializer(serializers.ModelSerializer):
    """
    Serializer for the Hotel model.

    - Allows updating only the `name`, `logo`, and `description` fields.
    - Other fields like `id`, `location`, `created_at`, and `updated_at` are read-only.
    """

    class Meta:
        model = Hotel
        fields = [
            "id",
            "name",
            "location",
            "logo",
            "description",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


class FacilityReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ApprovalStatus.choices)

    class Meta:
        model = Facility
        fields = ["status"]


class FacilitySerializer(serializers.ModelSerializer):
    submit = serializers.BooleanField(
        write_only=True, required=False, default=False)

    class Meta:
        model = Facility
        fields = [
            "id", "name", "status", "opening_time", "closing_time",
            "max_capacity", "created_at", "approved_at", "hotel", "submit"
        ]
        read_only_fields = ["id", "status",
                            "created_at", "approved_at", "hotel"]

    def create(self, validated_data):
        # Extract submit flag (not a model field)
        submit = validated_data.pop("submit", False)

        # Inject hotel from request context
        request = self.context.get("request")
        user = request.user
        position = getattr(getattr(user, "profile", None), "position", None)
        hotel = getattr(position, "hotel", None)
        if not hotel:
            raise serializers.ValidationError("User is not linked to a hotel.")

        # Decide approval-related fields
        status_value = (
            ApprovalStatus.PENDING_REVIEW if submit else ApprovalStatus.DRAFT
        )

        facility = Facility.objects.create(
            hotel=hotel,
            created_by=user,
            submitted_by=user if submit else None,
            status=status_value,
            **validated_data
        )
        return facility


class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(
        help_text="User email (used as username)"
    )
    password = serializers.CharField(
        write_only=True,
        help_text="User password"
    )


class LoginResponseSerializer(serializers.Serializer):
    access = serializers.CharField(help_text="JWT access token")
    refresh = serializers.CharField(help_text="JWT refresh token")
    profile = serializers.DictField(help_text="User profile data")
    groups = serializers.ListField(
        child=serializers.CharField(),
        help_text="List of user's groups including position-based ones"
    )


class LogoutRequestSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(required=True)


class AcceptOrRejectSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=['accept', 'reject'],
        help_text="Action to perform on the item: accept or reject"
    )


class StaffDetailSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer()

    class Meta:
        model = User
        fields = [
            "id", "first_name", "last_name", "email",
            "profile", "status", "email_is_verified",
        ]
