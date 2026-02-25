
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

# ──────────────────────────────────────────────────────────────
# Helper: fetch permissions for a given model and codename list
# ──────────────────────────────────────────────────────────────


def get_perms(app_label, model, codenames):
    ct = ContentType.objects.get(app_label=app_label, model=model.lower())
    return Permission.objects.filter(content_type=ct, codename__in=codenames)


class Command(BaseCommand):
    help = "Create default groups and attach their baseline permissions."

    def handle(self, *args, **options):
        # ---------------------------------------------------------------------
        # 1.  Define which Django permissions each group should get
        #     (add/change/delete/view are the four native permissions per model)
        # ---------------------------------------------------------------------
        groups_matrix = {
            "CONFIGURATION_INITIATOR": [
                *get_perms("users", "UserModel",
                           ["add_usermodel", "change_usermodel",
                            "view_usermodel"]),
                *get_perms("users", "Profile",
                           ["add_profile", "change_profile",
                            "view_profile"]),
                *get_perms("users", "Position",
                           ["add_position", "change_position",
                            "view_position"]),
                *get_perms("users", "Facility",
                           ["add_facility", "change_facility",
                            "view_facility"]),
                *get_perms("users", "Hotel",
                           ["view_hotel"]),
                *get_perms("users", "StaffSchedule",
                           ["add_staffschedule", "change_staffschedule",
                            "view_staffschedule"])

            ],
            "CONFIGURATION_APPROVER": [
                *get_perms("users", "UserModel", ["change_usermodel",
                                                  "view_usermodel"]),
                *get_perms("users", "Profile", ["change_profile",
                                                "view_profile"]),
                *get_perms("users", "Position", ["change_position",
                                                 "view_position"]),
                *get_perms("users", "Facility", ["change_facility",
                           "view_facility"]),
                *get_perms("users", "Hotel", ["view_hotel"]),
                *get_perms("users", "StaffSchedule", ["change_staffschedule",
                                                      "view_staffschedule"])

            ],
            "CONFIGURATION_VIEWER": [
                *get_perms("users", "UserModel", ["view_usermodel"]),
                *get_perms("users", "Profile", ["view_profile"]),
                *get_perms("users", "Position", ["view_position"]),
                *get_perms("users", "Facility", ["view_facility"]),
                *get_perms("users", "Hotel", ["view_hotel"]),
                *get_perms("users", "StaffSchedule", ["view_staffschedule"])],
            "MEMBERSHIP_INITIATOR": [
                *get_perms("membership", "Package", ["add_package",
                                                     "change_package",
                                                     "view_package"]),
                *get_perms("membership", "Member", ["add_member",
                                                    "change_member",
                                                    "view_member"]),
                *get_perms("membership", "Membership", ["add_membership",
                                                        "change_membership",
                                                        "view_membership"]),
                *get_perms("membership", "Attendance", ["add_attendance",
                                                        "change_attendance",
                                                        "view_attendance"]),
                *get_perms("membership", "MembershipHistory",
                           ["add_membershiphistory",
                            "change_membershiphistory",
                            "view_membershiphistory"]),
            ],
            "MEMBERSHIP_APPROVER": [
                *get_perms("membership", "Package", ["change_package",
                                                     "view_package"]),
                *get_perms("membership", "Member", ["change_member",
                                                    "view_member"]),
                *get_perms("membership", "Membership", ["change_membership",
                                                        "view_membership"]),
                *get_perms("membership", "Attendance", ["change_attendance",
                                                        "view_attendance"]),
                *get_perms("membership", "MembershipHistory",
                           ["change_membershiphistory",
                            "view_membershiphistory"]),
            ],
            "MEMBERSHIP_VIEWER": [
                *get_perms("membership", "Package", ["view_package"]),
                *get_perms("membership", "Member", ["view_member"]),
                *get_perms("membership", "Membership", ["view_membership"]),
                *get_perms("membership", "Attendance", ["view_attendance"]),
                *get_perms("membership", "MembershipHistory",
                           ["view_membershiphistory"]),
            ],
        }

        # ---------------------------------------------------------------------
        # 2.  Create / update groups and attach the permissions
        # ---------------------------------------------------------------------
        for group_name, perms in groups_matrix.items():
            group, created = Group.objects.get_or_create(name=group_name)
            group.permissions.set(perms)  # replace existing perms
            group.save()
            self.stdout.write(
                self.style.SUCCESS(
                    f"{'Created' if created else 'Updated'} group {group_name} "
                    f"with {group.permissions.count()} permissions."
                )
            )

            self.stdout.write(self.style.SUCCESS("✅ All groups bootstrapped!"))
