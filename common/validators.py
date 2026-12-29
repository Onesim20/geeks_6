from datetime import date

from django.utils import timezone
from rest_framework.exceptions import ValidationError

MIN_AGE = 18


def validate_age_from_token(token):
    birthdate = token.get('birthdate') if hasattr(token, 'get') else None

    if not birthdate:
        raise ValidationError('Укажите дату рождения, чтобы создать продукт.')

    born = date.fromisoformat(birthdate)
    today = timezone.localdate()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    if age < MIN_AGE:
        raise ValidationError('Вам должно быть 18 лет, чтобы создать продукт.')
