import re

from django.core.exceptions import ValidationError

# 996 + ещё 9 цифр = 12 цифр без плюса, пробелов и дефисов
PHONE_PATTERN = re.compile(r"996[0-9]{9}")


def validate_phone_number(value):
    if not PHONE_PATTERN.fullmatch(str(value)):
        raise ValidationError(
            "Номер телефона должен быть в формате 996XXXXXXXXX: "
            "12 цифр, начинается с 996, без плюса и пробелов.",
            code="invalid_phone_number",
        )
