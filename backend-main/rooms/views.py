from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema

from users.permissions import IsViewer
from users.utils import get_user_hotel
from system_configuration.api_response import standardized_response

from .analytics import get_dashboard_kpis


class DashboardKPIsView(APIView):
    permission_classes = [IsViewer("CONFIGURATION")]

    @extend_schema(
        summary="Get dashboard KPIs",
        description="Returns key performance indicators for the hotel dashboard",
        responses={200: dict},
        tags=["Hotel - Analytics"]
    )
    def get(self, request):
        hotel = get_user_hotel(request.user)
        if not hotel:
            return Response(
                {"detail": "No hotel associated with user"},
                status=status.HTTP_404_NOT_FOUND
            )

        kpis = get_dashboard_kpis(hotel)
        
        return standardized_response(
            data=kpis,
            message="Dashboard KPIs retrieved successfully",
            status=200
        )
