from django.contrib.auth.models import BaseUserManager
from django.core.exceptions import ValidationError

from users.validators import validate_phone_number


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The given email must be set")
        email = self.normalize_email(email)

        # Номер необязателен, но если он указан, он должен начинаться с 996
        phone_number = extra_fields.get("phone_number")
        if phone_number:
            validate_phone_number(phone_number)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        # Для суперпользователя номер обязателен
        if not extra_fields.get("phone_number"):
            raise ValidationError("Для суперпользователя номер телефона обязателен.")

        return self.create_user(email, password, **extra_fields)
