from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import AccessToken
from .models import Guest


class GuestJWTAuthentication(BaseAuthentication):
    """
    Custom authentication for guests using JWT tokens
    """
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return None
        
        try:
            token = auth_header.split(' ')[1]
            access_token = AccessToken(token)
            guest_id = access_token.get('guest_id')
            
            if not guest_id:
                return None
            
            guest = Guest.objects.get(id=guest_id, is_active=True)
            return (guest, None)
            
        except Guest.DoesNotExist:
            raise AuthenticationFailed('Guest not found or inactive')
        except Exception as e:
            raise AuthenticationFailed(f'Invalid token: {str(e)}')

    def authenticate_header(self, request):
        return 'Bearer'
