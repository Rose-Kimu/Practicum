from django.contrib import admin
from .models import Guest


@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'last_name', 'phone_number', 'is_active', 'email_verified', 'created_at']
    list_filter = ['is_active', 'email_verified', 'created_at']
    search_fields = ['email', 'first_name', 'last_name', 'phone_number']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Account Information', {
            'fields': ('id', 'email', 'password', 'is_active', 'email_verified')
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'phone_number', 'date_of_birth', 'nationality')
        }),
        ('Additional Details', {
            'fields': ('address', 'id_number', 'preferences')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
