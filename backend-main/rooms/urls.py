from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .viewsets import (
    RoomViewSet, RoomBookingViewSet, GuestFolioViewSet,
    FolioChargeViewSet, FolioPaymentViewSet
)
from .views import DashboardKPIsView

router = DefaultRouter()
router.register(r'rooms', RoomViewSet, basename='room')
router.register(r'bookings', RoomBookingViewSet, basename='booking')
router.register(r'folios', GuestFolioViewSet, basename='folio')
router.register(r'charges', FolioChargeViewSet, basename='charge')
router.register(r'payments', FolioPaymentViewSet, basename='payment')

urlpatterns = [
    path('', include(router.urls)),
    path('analytics/kpis/', DashboardKPIsView.as_view(), name='dashboard-kpis'),
]
