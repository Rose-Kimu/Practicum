from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.guest_register, name='guest-register'),
    path('login/', views.guest_login, name='guest-login'),
    path('profile/', views.guest_profile, name='guest-profile'),
    path('profile/update/', views.guest_profile_update, name='guest-profile-update'),
    path('change-password/', views.guest_change_password, name='guest-change-password'),
]
