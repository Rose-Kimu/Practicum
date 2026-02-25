# core/serializers.py
from django.db import transaction
from rest_framework.validators import UniqueValidator
from datetime import timedelta
from rest_framework import serializers

from membership.enums import MembershipActionEnums, PackageStatus
from users.models import Facility
from users.utils import get_user_hotel
from .models import Member, Membership, Attendance, MembershipHistory, Package, Payment
from django.db.models import Q
from django.utils import timezone


class MembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membership
        fields = ['id', 'assigned_package', 'package_price',
                  'membership_start', 'membership_end',
                  'visits_remaining', 'created_at',
                  'last_updated']


class MemberSerializer(serializers.ModelSerializer):
    memberships = MembershipSerializer(many=True, read_only=True)

    class Meta:
        model = Member
        fields = ['id', 'unique_id', 'fullname', 'email',
                  'phone', 'memberships', 'created_at',
                  'last_updated']
        read_only_fields = ['id', 'unique_id',
                            'created_at', 'last_updated', 'memberships']


class MembershipDetailSerializer(serializers.ModelSerializer):
    member = serializers.SerializerMethodField()
    assigned_package = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = ['id', 'member', 'assigned_package', 'package_price',
                  'membership_start', 'membership_end',
                  'visits_remaining', 'created_at',
                  'last_updated']

    def get_assigned_package(self, obj):
        package = obj.assigned_package
        if package:
            return {
                "id": package.id,
                "name": package.name,
                "price": package.price,
                "duration_days": package.duration_days,
                "category": package.get_category_display(),
                "facilities": [
                    {"id": facility.id, "name": facility.name}
                    for facility in package.included_facilities.all()
                ],
                "maximum_visits": package.maximum_visits,
                "status": package.get_status_display(),
            }
        return None

    def get_member(self, obj):
        member = obj.member
        if member:
            return {
                "id": member.id,
                "unique_id": member.unique_id,
                "fullname": member.fullname,
                "email": member.email,
                "phone": member.phone,
            }
        return None


class AttendanceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ['membership', 'facility']

    def validate(self, attrs):
        membership = attrs['membership']
        package = membership.assigned_package
        today = timezone.now().date()

        # 1️⃣ Membership not started yet
        if today < membership.membership_start:
            raise serializers.ValidationError({
                "membership": "Membership has not started yet."
            })

        # 2️⃣ Membership expired
        if today > membership.membership_end:
            raise serializers.ValidationError({
                "membership": "Membership has expired."
            })

        # 3️⃣ No package → allow (or enforce if you want)
        if not package:
            return attrs

        # 4️⃣ Unlimited visits → allow
        if package.maximum_visits is None:
            return attrs

        # 5️⃣ Visits exhausted
        if (
            membership.visits_remaining is not None
            and membership.visits_remaining <= 0
        ):
            raise serializers.ValidationError({
                "membership": "No visits remaining for this membership."
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        request = self.context['request']
        membership = validated_data['membership']
        package = membership.assigned_package

        validated_data['entry_time'] = timezone.now()
        validated_data['staff_on_duty'] = request.user

        # Deduct visit only for limited packages
        if package and package.maximum_visits is not None:
            if membership.visits_remaining is None:
                membership.visits_remaining = package.maximum_visits - 1
            else:
                membership.visits_remaining -= 1

            membership.save(update_fields=['visits_remaining'])

        return super().create(validated_data)


class AttendanceSerializer(serializers.ModelSerializer):
    facility = serializers.SerializerMethodField()
    member = serializers.SerializerMethodField()
    membership = serializers.SerializerMethodField()
    staff_on_duty = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = [
            "id",
            "facility",
            "member",
            "membership",
            "staff_on_duty",
            "entry_time",
            "exit_time",
            "created_at",
            "last_updated",
        ]

    def get_member_name(self, obj):
        member = obj.membership.member
        return f"{member.fullname}".strip()

    def get_facility(self, obj):
        facility = obj.facility
        return {
            "id": facility.id,
            "name": facility.name,
        }

    def get_member(self, obj):
        member = obj.membership.member
        return {
            "id": member.id,
            "fullname": self.get_member_name(obj),
            "unique_id": member.unique_id,
        }

    def get_membership(self, obj):
        membership = obj.membership
        return {
            "id": membership.id,
            "membership_start": membership.membership_start,
            "membership_end": membership.membership_end,
        }

    def get_staff_on_duty(self, obj):
        staff = obj.staff_on_duty
        if staff:
            return {
                "id": staff.id,
                "name": staff.get_full_name(),
            }
        return None


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'member_id', 'amount', 'payment_method',
                  'membership_type', 'transaction_id', 'created_at',
                  'last_updated']


class PackageSerializer(serializers.ModelSerializer):
    included_facilities = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Facility.objects.all()
    )

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        rep['included_facilities'] = [
            {"id": facility.id,
             "name": facility.name
             } for facility in instance.included_facilities.all()
        ]
        return rep

    class Meta:
        model = Package
        fields = [
            'id', 'name', 'price', 'duration_days', 'category',
            'maximum_visits', 'included_facilities',
            'status', 'created_at', 'last_updated'
        ]
        read_only_fields = ['id', 'status', 'created_at', 'last_updated']

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class PackageReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=PackageStatus.choices
    )


class MembershipCreateSerializer(serializers.Serializer):
    fullname = serializers.CharField(max_length=250)
    phone = serializers.CharField(
        max_length=20, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    assigned_package = serializers.UUIDField()     # Package ID
    membership_start = serializers.DateField()

    def validate(self, data):
        if not data.get("phone") and not data.get("email"):
            raise serializers.ValidationError(
                "Provide either phone or email to identify the member."
            )
        return data

    def create(self, validated_data):
        phone = validated_data.get("phone")
        email = validated_data.get("email")
        fullname = validated_data.get("fullname")
        membership_start = validated_data.get("membership_start")
        package_id = validated_data.get("assigned_package")
        request = self.context.get("request")
        user = request.user if request else None

        # -------------------------------
        # 1. Member Lookup or Creation
        # -------------------------------
        member = Member.objects.filter(
            Q(phone=phone) | Q(email=email)
        ).first()

        if not member:
            member = Member.objects.create(
                fullname=fullname,
                phone=phone,
                email=email,
                created_by=user,
                hotel=get_user_hotel(user)

            )

        # Fetch package
        try:
            package = Package.objects.get(id=package_id,
                                          status=PackageStatus.ACTIVE)
        except Package.DoesNotExist:
            raise serializers.ValidationError(
                {"assigned_package": "Invalid package ID."})

        # -------------------------------
        # 2. Membership Business Rules
        # -------------------------------
        active_membership = Membership.objects.filter(
            member=member,
            membership_end__gte=timezone.now().date()
        ).order_by('-membership_end').first()

        # CASE 1: No active membership → create normally
        if not active_membership:
            membership_end = membership_start + \
                timedelta(days=package.duration_days)
            membership = Membership.objects.create(
                member=member,
                assigned_package=package,
                package_price=package.price,
                membership_start=membership_start,
                membership_end=membership_end,
                visits_remaining=package.maximum_visits
                if package.maximum_visits > 0 else None,
                created_by=user
            )

            MembershipHistory.objects.create(
                member=member,
                membership=membership,
                action=MembershipActionEnums.CREATE,
                package=package,
                new_membership_end=membership_end,
                performed_by=user
            )
            return membership

        # CASE 2: Active membership exists with SAME package → EXTEND
        if active_membership.assigned_package_id == package.id:
            # extension starts after last expiry
            new_start = active_membership.membership_end
            new_end = new_start + timedelta(days=package.duration_days)

            membership = Membership.objects.create(
                member=member,
                assigned_package=package,
                package_price=package.price,
                membership_start=new_start,
                membership_end=new_end,
                visits_remaining=package.maximum_visits
                if package.maximum_visits > 0 else None,
                created_by=user
            )

            MembershipHistory.objects.create(
                member=member,
                membership=membership,
                action=MembershipActionEnums.EXTEND,
                package=package,
                old_membership_end=active_membership.membership_end,
                new_membership_end=new_end,
                performed_by=user
            )
            return membership

        # CASE 3: Active membership BUT different package → must start AFTER expiry
        if membership_start <= active_membership.membership_end:
            raise serializers.ValidationError(
                f"New package must start after current membership expires on "
                f"{active_membership.membership_end}."
            )

        # Allowed new membership with different package AFTER expiry
        membership_end = membership_start + \
            timedelta(days=package.duration_days)
        membership = Membership.objects.create(
            member=member,
            assigned_package=package,
            package_price=package.price,
            membership_start=membership_start,
            membership_end=membership_end,
            visits_remaining=package.maximum_visits
            if package.maximum_visits > 0 else None,
            created_by=user
        )

        MembershipHistory.objects.create(
            member=member,
            membership=membership,
            action=MembershipActionEnums.UPGRADE
            if package.price > active_membership.package_price
            else MembershipActionEnums.DOWNGRADE,
            package=package,
            old_membership_end=active_membership.membership_end,
            new_membership_end=membership_end,
            performed_by=user
        )

        return membership


class AddMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membership
        fields = [
            "id",
            "member",
            "assigned_package",
            "package_price",
            "membership_start",
            "membership_end",
            "visits_remaining",
            "created_at",
            "last_updated",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "last_updated",
            "package_price",
            "membership_end",
            "visits_remaining",
        ]

    def create(self, validated_data):
        package = validated_data.get("assigned_package")
        membership_start = validated_data.get("membership_start")

        if not package:
            raise serializers.ValidationError(
                {"assigned_package": "A package must be selected."}
            )

        # Compute fields automatically
        validated_data["membership_end"] = membership_start + timedelta(
            days=package.duration_days
        )
        validated_data["package_price"] = package.price
        validated_data["visits_remaining"] = package.maximum_visits \
            if package.maximum_visits > 0 else None
        validated_data["created_by"] = self.context["request"].user

        return super().create(validated_data)


class NewJoinerSerializer(serializers.Serializer):
    # ---- Member fields ----
    fullname = serializers.CharField()
    email = serializers.EmailField(
        required=False, allow_null=True, allow_blank=True,
        validators=[UniqueValidator(
            queryset=Member.objects.all(), message="Email already exists.")]
    )
    phone = serializers.CharField(
        validators=[UniqueValidator(
            queryset=Member.objects.all(), message="Phone already exists.")]
    )

    # ---- Membership fields ----
    assigned_package = serializers.PrimaryKeyRelatedField(
        queryset=Package.objects.all()
    )
    membership_start = serializers.DateField()

    def create(self, validated_data):
        request = self.context["request"]

        # Extract membership data
        package = validated_data.pop("assigned_package")
        membership_start = validated_data.pop("membership_start")

        # Create member
        member = Member.objects.create(
            **validated_data,
            created_by=request.user,
            hotel=get_user_hotel(request.user)
        )

        # Create membership
        Membership.objects.create(
            member=member,
            assigned_package=package,
            membership_start=membership_start,
            membership_end=membership_start +
            timedelta(days=package.duration_days),
            package_price=package.price,
            visits_remaining=(
                package.maximum_visits if package.maximum_visits > 0 else None
            ),
            created_by=request.user,
        )

        return member
