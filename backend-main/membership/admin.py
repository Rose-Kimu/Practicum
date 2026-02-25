from django.contrib import admin

from membership.models import Member, Membership

# Register your models here.


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('id',
                    'member',
                    'assigned_package',
                    'package_price',
                    'membership_start',
                    'membership_end',
                    'visits_remaining')
    search_fields = ('member__fullname', 'assigned_package__name')


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('unique_id',
                    'fullname',
                    'email',
                    'phone',
                    'created_at')
    search_fields = ('unique_id', 'first_name', 'last_name', 'email', 'phone')
