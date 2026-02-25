from rest_framework.viewsets import GenericViewSet
from rest_framework import viewsets, mixins
from rest_framework.response import Response

from system_configuration.api_response import standardized_response


class StandardizedModelViewSet(mixins.CreateModelMixin,
                               mixins.UpdateModelMixin,
                               mixins.RetrieveModelMixin,
                               mixins.ListModelMixin,
                               viewsets.GenericViewSet):
    success_messages = {
        "create": "Creation is successful.",
        "retrieve": "DDetails retrieved.",
        "update": "Update is successful.",
        "partial_update": "Partial update is successful.",
        "list": "List retrieved.",
        "review": "Review is successful.",
        "soft_delete": "Soft delete is successful.",
        "expired": "Expiration is successful.",
        "historique": "Historique is successful.",
        "change_status": "Change status is successful.",
        "dashboard": "Dashboard is successful."
    }

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return self._format_response(response, "create")

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        return self._format_response(response, "retrieve")

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return self._format_response(response, "update")

    def partial_update(self, request, *args, **kwargs):
        response = super().partial_update(request, *args, **kwargs)
        return self._format_response(response, "partial_update")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return self._format_response(response, "list")

    def _format_response(self, response, action, message=None):
        data = response.data
        status_code = response.status_code
        is_success = status_code < 400

        # If response is already standardized, return as-is
        if isinstance(data, dict) and data.get("success") is not None:
            return response

        return Response(
            {
                "success": is_success,
                "message": (
                    message
                    if message
                    else self.success_messages.get(action, "")
                ),
                "data": data if is_success else None,
                "errors": None if is_success else data,
            },
            status=status_code,
        )

    def _error_response(self, message, error_details=None, status=400):
        return Response({
            "success": False,
            "message": message,
            "data": None,
            "errors": error_details
        }, status=status)


class StandardizedResponseMixin(GenericViewSet):
    """
    Mixin that wraps all DRF responses into a standardized format
    using `standardized_response`.
    """

    def finalize_response(self, request, response, *args, **kwargs):
        # Skip if it's already our standardized format
        if getattr(response, "standardized", False):
            return super().finalize_response(request, response, *args, **kwargs)

        # Determine response data, message, status
        data = getattr(response, "data", None)
        status_code = getattr(response, "status_code", 200)

        # Handle errors from DRF exceptions
        errors = None
        if 400 <= status_code < 600:
            errors = data
            data = None

        # Wrap it in standardized response
        response = standardized_response(
            data=data,
            status=status_code,
            errors=errors,
        )
        # Mark as standardized to avoid double-wrapping
        response.standardized = True

        return super().finalize_response(request, response, *args, **kwargs)
