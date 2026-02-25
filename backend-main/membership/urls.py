# hotel/urls.py
from rest_framework.routers import DefaultRouter
from membership.viewsets import (AttendanceViewSet, PackageViewSet,
                                 MembershipViewSet,
                                 MembersViewset)
from .views import (VerifyMembership,)
from django.urls import path, include

router = DefaultRouter()
router.register(r"packages", PackageViewSet, basename="package")
router.register(r"memberships", MembershipViewSet,
                basename="membership")
router.register(r"members", MembersViewset,
                basename="member")
router.register(r"attendances",
                AttendanceViewSet, basename="attendance")


urlpatterns = [
    path('', include(router.urls)),
    path('verify/<str:unique_id>/',
         VerifyMembership.as_view(), name='verify-membership')
]
