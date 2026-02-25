from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.hashers import check_password

from .models import Guest
from .serializers import (
    GuestRegistrationSerializer,
    GuestLoginSerializer,
    GuestSerializer,
    GuestProfileUpdateSerializer,
    ChangePasswordSerializer
)
from .authentication import GuestJWTAuthentication
from .permissions import IsGuest


def get_tokens_for_guest(guest):
    """Generate JWT tokens for guest"""
    refresh = RefreshToken()
    refresh['guest_id'] = str(guest.id)
    refresh['email'] = guest.email
    refresh['type'] = 'guest'
    
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


@api_view(['POST'])
@permission_classes([AllowAny])
def guest_register(request):
    """Register a new guest"""
    serializer = GuestRegistrationSerializer(data=request.data)
    
    if serializer.is_valid():
        guest = serializer.save()
        tokens = get_tokens_for_guest(guest)
        
        return Response({
            'success': True,
            'message': 'Registration successful',
            'data': {
                'guest': GuestSerializer(guest).data,
                'tokens': tokens
            }
        }, status=status.HTTP_201_CREATED)
    
    return Response({
        'success': False,
        'message': 'Registration failed',
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def guest_login(request):
    """Login for guests"""
    serializer = GuestLoginSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'message': 'Invalid credentials',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    email = serializer.validated_data['email']
    password = serializer.validated_data['password']
    
    try:
        guest = Guest.objects.get(email=email)
        
        if not guest.is_active:
            return Response({
                'success': False,
                'message': 'Account is inactive'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if not guest.check_password(password):
            return Response({
                'success': False,
                'message': 'Invalid credentials'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        tokens = get_tokens_for_guest(guest)
        
        return Response({
            'success': True,
            'message': 'Login successful',
            'data': {
                'guest': GuestSerializer(guest).data,
                'tokens': tokens
            }
        }, status=status.HTTP_200_OK)
        
    except Guest.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Invalid credentials'
        }, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['GET'])
@authentication_classes([GuestJWTAuthentication])
@permission_classes([IsGuest])
def guest_profile(request):
    """Get guest profile"""
    serializer = GuestSerializer(request.user)
    return Response({
        'success': True,
        'message': 'Profile retrieved successfully',
        'data': serializer.data
    })


@api_view(['PUT', 'PATCH'])
@authentication_classes([GuestJWTAuthentication])
@permission_classes([IsGuest])
def guest_profile_update(request):
    """Update guest profile"""
    serializer = GuestProfileUpdateSerializer(
        request.user,
        data=request.data,
        partial=request.method == 'PATCH'
    )
    
    if serializer.is_valid():
        serializer.save()
        return Response({
            'success': True,
            'message': 'Profile updated successfully',
            'data': GuestSerializer(request.user).data
        })
    
    return Response({
        'success': False,
        'message': 'Update failed',
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@authentication_classes([GuestJWTAuthentication])
@permission_classes([IsGuest])
def guest_change_password(request):
    """Change guest password"""
    serializer = ChangePasswordSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'message': 'Validation failed',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    guest = request.user
    
    if not guest.check_password(serializer.validated_data['old_password']):
        return Response({
            'success': False,
            'message': 'Current password is incorrect'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    guest.set_password(serializer.validated_data['new_password'])
    guest.save()
    
    return Response({
        'success': True,
        'message': 'Password changed successfully'
    })
