from rest_framework import serializers
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "Success example",
            value={
                "status": "success",
                "code": 200,
                "message": "Request successful",
                "data": {},
                "errors": None,
            },
            response_only=True,
        ),
        OpenApiExample(
            "Error example",
            value={
                "status": "error",
                "code": 400,
                "message": "Invalid input",
                "data": None,
                "errors": {"field": ["error detail"]},
            },
            response_only=True,
        ),
    ]
)
class StandardizedResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    code = serializers.IntegerField()
    message = serializers.CharField(allow_null=True)
    data = serializers.JSONField(allow_null=True)
    errors = serializers.JSONField(allow_null=True)
