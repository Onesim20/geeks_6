import os

import requests
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import CreateAPIView
from rest_framework.response import Response

from users.models import ConfirmationCode, CustomUser
from users.serializers import CustomTokenObtainPairSerializer, OauthCodeSerializer


class GoogleLoginAPIView(CreateAPIView):
    serializer_class = OauthCodeSerializer
    authentication_classes = [] 
    def get(self, request, *args, **kwargs):

        return Response({"code": request.query_params.get("code")})

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

      
        token_data = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": serializer.validated_data["code"],
                "client_id": os.environ.get("GOOGLE_CLIENT_ID"),
                "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET"),
                "redirect_uri": os.environ.get("GOOGLE_REDIRECT_URI"),
                "grant_type": "authorization_code",
            },
            timeout=10,
        ).json()

        access_token = token_data.get("access_token")
        if not access_token:
            return Response(
                {"error": token_data.get("error", "Не удалось получить access_token")},
                status=status.HTTP_400_BAD_REQUEST,
            )

       
        user_info = requests.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        ).json()

        email = user_info.get("email")
        if not email or not user_info.get("email_verified"):
            return Response(
                {"error": "Google не подтвердил email"},
                status=status.HTTP_400_BAD_REQUEST,
            )


       
        user = CustomUser.objects.filter(email__iexact=email).first()
        if user is None:
            user = CustomUser(email=email, registration_source="google")
            user.set_unusable_password()  
        elif not user.is_active:
            
            user.set_unusable_password()

       
        user.first_name = user_info.get("given_name", "")[:150]
        user.last_name = user_info.get("family_name", "")[:150]
        user.is_active = True
        user.last_login = timezone.now()
        user.save()
        ConfirmationCode.objects.filter(user=user).delete()
        refresh = CustomTokenObtainPairSerializer.get_token(user)
        return Response(
            {"access_token": str(refresh.access_token), "refresh_token": str(refresh)},
            status=status.HTTP_200_OK,
        )
