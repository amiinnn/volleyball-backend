from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.authtoken.models import Token
from django.utils.translation import gettext_lazy as _

from .serializers import RegisterSerializer, LoginSerializer, ResetPasswordSerializer

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                "status": "success",
                "message": _("ثبت‌نام با موفقیت انجام شد."),
                "data": {
                    "token": token.key,
                    "user": {
                        "email": user.email,
                        "full_name": user.full_name,
                        "national_id": user.national_id,
                        "phone": user.phone
                    }
                }
            }, status=status.HTTP_201_CREATED)
        return Response({
            "status": "error",
            "message": _("خطا در ثبت‌نام"),
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                "status": "success",
                "message": _("ورود موفقیت‌آمیز بود."),
                "data": {
                    "token": token.key,
                    "user": {
                        "email": user.email,
                        "full_name": user.full_name,
                        "national_id": user.national_id,
                        "phone": user.phone
                    }
                }
            }, status=status.HTTP_200_OK)
        return Response({
            "status": "error",
            "message": _("Error in Login"),
            "errors": serializer.errors
        }, status=status.HTTP_401_UNAUTHORIZED)

class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "status": "success",
                "message": _("password changed")
            }, status=status.HTTP_200_OK)
        return Response({
            "status": "error",
            "message": _("Error"),
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
