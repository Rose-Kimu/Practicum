from .models import Hotel, Facility, Position, UserModel, Profile, FacilityStaffFeedback
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

# Register your models here.


@admin.register(UserModel)
class UserAdmin(BaseUserAdmin):
    model = UserModel
    list_display = ("id", "email", "first_name", "last_name",
                    "status", "is_staff", "email_is_verified")
    list_filter = ("status", "is_staff", "is_active", "groups")
    search_fields = ("email", "first_name", "last_name", "email_is_verified",
                     "status")
    ordering = ("email",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Personal info"), {"fields": ("first_name", "last_name")}),
        (_("Permissions"), {"fields": ("is_staff",
         "is_active", "groups", "user_permissions")}),
        (_("Status Info"), {"fields": ("status", "email_is_verified")}),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "password1",
                       "password2", "status", "is_staff", "is_active",
                       "groups"),
        }),
    )


class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "date_of_birth",
                    "gender",
                    "position",
                    "phone_number",
                    "nationality",
                    "residence_address",
                    "contract_expiry_date",
                    "joining_date",
                    "get_facilities",
                    "photo_url")
    search_fields = ("user__email", "phone_number")

    def get_facilities(self, obj):
        return ", ".join([f.name for f in obj.facilities.all()])
    get_facilities.short_description = 'Facilities'


@admin.register(Hotel)
class HotelAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "location", "logo",
                    "created_at", "created_by")
    search_fields = ("name", "location")
    ordering = ("-created_at",)


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "hotel",
                    "description",
                    "status",
                    "opening_time",
                    "closing_time",
                    "max_capacity",
                    "created_at", "created_by")
    search_fields = ("name", "location")
    ordering = ("-created_at",)


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "hotel", "status",
                    "created_at", "created_by")
    search_fields = ("name", "hotel__name", "facility__name")
    ordering = ("-created_at",)


@admin.register(FacilityStaffFeedback)
class FacilityStaffFeedbackAdmin(admin.ModelAdmin):
    list_display = ("facility", "staff", "rating", "submitted_at")
    list_filter = ("rating", "facility")
    search_fields = ("facility__name", "staff__email", "comment")


admin.site.register(Profile, ProfileAdmin)
admin.site.site_header = "Hotel Management Admin"
admin.site.site_title = "Hotel Management Admin"
admin.site.index_title = "Hotel Management Admin"
