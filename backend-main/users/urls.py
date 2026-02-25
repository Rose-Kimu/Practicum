
from django.urls import path, include
from .views import (MyHotelView, UserCreateView, GetEnums,
                    LoginView, LogoutView, GroupListView, RegisterView)
from .viewsets import (
    FacilityViewSet, PositionViewSet, HotelViewSet,
    StaffDetailViewSet, FacilityStaffFeedbackViewSet
)
from rest_framework.routers import DefaultRouter


router = DefaultRouter()
router.register(r"positions", PositionViewSet, basename="position")
router.register(r"facilities", FacilityViewSet, basename="facility")
router.register(r"hotels", HotelViewSet, basename="hotel")
router.register(r"staff", StaffDetailViewSet, basename="user")
router.register(r"facility-feedback", FacilityStaffFeedbackViewSet, basename="facility-feedback")

urlpatterns = [
    path("", include(router.urls)),
    path('users/', UserCreateView.as_view(),
         name='admin-user-create'),
    path('users/enums/', GetEnums.as_view(),
         name='admin-user-enums'),
    path('groups/', GroupListView.as_view(), name='admin-group-list'),
    path('register/', RegisterView.as_view(), name='user-register'),
    path('login/', LoginView.as_view(), name='user-login'),
    path('logout/', LogoutView.as_view(), name='user-logout'),
    path("hotel/me/", MyHotelView.as_view(), name="my-hotel"),
]
