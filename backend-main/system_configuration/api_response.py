from rest_framework.response import Response


def standardized_response(data=None, message=None, status=200, errors=None):
    return Response({
        "status": "success" if status < 400 else "error",
        "code": status,
        "message": message or ("Request successful" if status < 400 else "An error occurred"),
        "data": data,
        "errors": errors,
    }, status=status)
