from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from users.managers import CustomUserManager
from users.validators import validate_phone_number


class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    married = models.BooleanField(default=True)
    phone_number = models.CharField(
        max_length=12,
        null=True,
        blank=True,
        validators=[validate_phone_number],
        help_text="Формат: 996XXXXXXXXX. Обязателен только для суперпользователя.",
    )
    birthdate = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)

    # ДЗ 4: данные из Google и источник регистрации
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    registration_source = models.CharField(
        max_length=20,
        choices=[("local", "Local"), ("google", "Google"), ("facebook", "Facebook")],
        default="local",
    )

    objects = CustomUserManager()

    REQUIRED_FIELDS = ["married", "phone_number"]
    USERNAME_FIELD = 'email'

    def clean(self):
        super().clean()
        if self.is_superuser and not self.phone_number:
            raise ValidationError(
                {"phone_number": "Для суперпользователя номер телефона обязателен."}
            )

    def __str__(self) -> str:
        return self.email or ""


class ConfirmationCode(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='confirmation_code')
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Код подтверждения для {self.user.email}"