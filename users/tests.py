from io import StringIO
from unittest import mock

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from rest_framework.test import APITestCase

from users.models import ConfirmationCode, CustomUser
from users.validators import validate_phone_number

GOOD_PHONE = "996555123456"
PASSWORD = "StrongPass_123"

REGISTER_URL = "/api/v1/users/registration/"
CONFIRM_URL = "/api/v1/users/confirm/"
LOGIN_URL = "/api/v1/users/authorization/"


class PhoneValidatorTests(TestCase):
    def test_valid_number(self):
        validate_phone_number(GOOD_PHONE)

    def test_invalid_numbers(self):
        bad_numbers = [
            "555123456",        # нет 996
            "+996555123456",    # с плюсом
            "99655512345",      # 11 цифр
            "9965551234567",    # 13 цифр
            "99655512345a",     # буква
            "996 555 123456",   # пробелы
            "",
        ]
        for number in bad_numbers:
            with self.subTest(number=number):
                with self.assertRaises(ValidationError):
                    validate_phone_number(number)


class ManagerTests(TestCase):
    def test_create_user_without_phone(self):
        user = CustomUser.objects.create_user(email="user@example.com", password=PASSWORD)
        self.assertIsNone(user.phone_number)
        self.assertNotEqual(user.password, PASSWORD)  # в базе лежит хеш
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_superuser)

    def test_create_user_with_phone(self):
        user = CustomUser.objects.create_user(
            email="user@example.com", password=PASSWORD, phone_number=GOOD_PHONE
        )
        self.assertEqual(user.phone_number, GOOD_PHONE)

    def test_create_user_with_bad_phone(self):
        with self.assertRaises(ValidationError):
            CustomUser.objects.create_user(
                email="user@example.com", password=PASSWORD, phone_number="555123456"
            )
        self.assertEqual(CustomUser.objects.count(), 0)

    def test_create_user_without_email(self):
        with self.assertRaises(ValueError):
            CustomUser.objects.create_user(email="", password=PASSWORD)

    def test_create_superuser_without_phone(self):
        with self.assertRaises(ValidationError):
            CustomUser.objects.create_superuser(email="root@example.com", password=PASSWORD)
        self.assertEqual(CustomUser.objects.count(), 0)

    def test_create_superuser_with_bad_phone(self):
        with self.assertRaises(ValidationError):
            CustomUser.objects.create_superuser(
                email="root@example.com", password=PASSWORD, phone_number="12345"
            )
        self.assertEqual(CustomUser.objects.count(), 0)

    def test_create_superuser_ok(self):
        user = CustomUser.objects.create_superuser(
            email="root@example.com", password=PASSWORD, phone_number=GOOD_PHONE
        )
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_active)
        self.assertEqual(user.phone_number, GOOD_PHONE)


class ModelCleanTests(TestCase):
    def test_superuser_requires_phone(self):
        user = CustomUser(email="root@example.com", is_superuser=True)
        with self.assertRaises(ValidationError) as ctx:
            user.full_clean(exclude=["password"])
        self.assertIn("phone_number", ctx.exception.message_dict)

    def test_regular_user_does_not_require_phone(self):
        CustomUser(email="user@example.com").full_clean(exclude=["password"])

    def test_bad_format_is_rejected_for_everyone(self):
        user = CustomUser(email="user@example.com", phone_number="12345")
        with self.assertRaises(ValidationError) as ctx:
            user.full_clean(exclude=["password"])
        self.assertIn("phone_number", ctx.exception.message_dict)


class MockTTY:
    def isatty(self):
        return True


class CreateSuperuserCommandTests(TestCase):
    def run_noinput(self, **options):
        call_command(
            "createsuperuser",
            interactive=False,
            email="root@example.com",
            married=True,
            stdout=StringIO(),
            stderr=StringIO(),
            **options,
        )

    def test_noinput_without_phone_fails(self):
        with self.assertRaises(CommandError):
            self.run_noinput()
        self.assertEqual(CustomUser.objects.count(), 0)

    def test_noinput_with_bad_phone_fails(self):
        with self.assertRaises(CommandError):
            self.run_noinput(phone_number="12345")
        self.assertEqual(CustomUser.objects.count(), 0)

    def test_noinput_with_good_phone_creates_superuser(self):
        self.run_noinput(phone_number=GOOD_PHONE)
        user = CustomUser.objects.get(email="root@example.com")
        self.assertTrue(user.is_superuser)
        self.assertEqual(user.phone_number, GOOD_PHONE)

    def test_interactive_blank_phone_is_rejected(self):
        answers = iter(["root@example.com", "True", ""])  # email, married, phone
        with mock.patch("builtins.input", lambda *args, **kwargs: next(answers)), \
                mock.patch("getpass.getpass", return_value=PASSWORD):
            with self.assertRaises(CommandError):
                call_command(
                    "createsuperuser",
                    interactive=True,
                    stdin=MockTTY(),
                    stdout=StringIO(),
                    stderr=StringIO(),
                )
        self.assertEqual(CustomUser.objects.count(), 0)


class RegistrationApiTests(APITestCase):
    def register(self, **data):
        payload = {"email": "user@example.com", "password": PASSWORD}
        payload.update(data)
        return self.client.post(REGISTER_URL, payload, format="json")

    def test_register_without_phone(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        user = CustomUser.objects.get(email="user@example.com")
        self.assertFalse(user.is_active)
        self.assertIsNone(user.phone_number)
        self.assertEqual(response.data["user_id"], user.id)
        self.assertEqual(
            response.data["confirmation_code"], ConfirmationCode.objects.get(user=user).code
        )

    def test_register_with_phone(self):
        response = self.register(phone_number=GOOD_PHONE)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(CustomUser.objects.get().phone_number, GOOD_PHONE)

    def test_register_with_blank_phone(self):
        response = self.register(phone_number="")
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(CustomUser.objects.get().phone_number)

    def test_register_with_bad_phone(self):
        for number in ["555123456", "+996555123456", "99655512345"]:
            with self.subTest(number=number):
                response = self.register(phone_number=number)
                self.assertEqual(response.status_code, 400)
                self.assertIn("phone_number", response.data)
        self.assertEqual(CustomUser.objects.count(), 0)

    def test_register_duplicate_email_returns_400(self):
        self.assertEqual(self.register().status_code, 201)
        for email in ["user@example.com", "USER@example.com", "user@EXAMPLE.com"]:
            with self.subTest(email=email):
                response = self.register(email=email)
                self.assertEqual(response.status_code, 400)
                self.assertIn("email", response.data)
        self.assertEqual(CustomUser.objects.count(), 1)

    def test_register_requires_email_and_password(self):
        response = self.client.post(REGISTER_URL, {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)
        self.assertIn("password", response.data)


class ConfirmAndLoginApiTests(APITestCase):
    def setUp(self):
        response = self.client.post(
            REGISTER_URL, {"email": "user@example.com", "password": PASSWORD}, format="json"
        )
        self.user_id = response.data["user_id"]
        self.code = response.data["confirmation_code"]

    def test_full_flow(self):
        credentials = {"email": "user@example.com", "password": PASSWORD}

        # до подтверждения войти нельзя
        self.assertEqual(self.client.post(LOGIN_URL, credentials, format="json").status_code, 401)

        confirm = self.client.post(
            CONFIRM_URL, {"user_id": self.user_id, "code": self.code}, format="json"
        )
        self.assertEqual(confirm.status_code, 200)
        self.assertTrue(CustomUser.objects.get(id=self.user_id).is_active)
        self.assertFalse(ConfirmationCode.objects.filter(user_id=self.user_id).exists())

        login = self.client.post(LOGIN_URL, credentials, format="json")
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data["key"], confirm.data["key"])

    def test_wrong_code(self):
        wrong = "000000" if self.code != "000000" else "111111"
        response = self.client.post(
            CONFIRM_URL, {"user_id": self.user_id, "code": wrong}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CustomUser.objects.get(id=self.user_id).is_active)

    def test_wrong_password(self):
        self.client.post(CONFIRM_URL, {"user_id": self.user_id, "code": self.code}, format="json")
        response = self.client.post(
            LOGIN_URL, {"email": "user@example.com", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, 401)


class SwaggerTests(APITestCase):
    def body_properties(self, schema, suffix):
        path = next(p for p in schema["paths"] if p.endswith(suffix))
        ref = schema["paths"][path]["post"]["parameters"][0]["schema"]["$ref"]
        return schema["definitions"][ref.split("/")[-1]]["properties"]

    def test_registration_and_login_are_described(self):
        schema = self.client.get("/swagger.json/").json()

        register = self.body_properties(schema, "registration/")
        self.assertEqual(set(register), {"email", "password", "phone_number"})
        self.assertEqual(register["email"]["format"], "email")

        login = self.body_properties(schema, "authorization/")
        self.assertEqual(set(login), {"email", "password"})


class AdminTests(TestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_superuser(
            email="root@example.com", password=PASSWORD, phone_number=GOOD_PHONE
        )
        self.client.force_login(self.admin)
        self.add_url = "/admin/users/customuser/add/"

    def add_form_data(self, **extra):
        data = {
            "email": "new@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        data.update(extra)
        return data

    def test_pages_open(self):
        self.assertEqual(self.client.get("/admin/users/customuser/").status_code, 200)
        self.assertEqual(self.client.get(self.add_url).status_code, 200)
        change_url = f"/admin/users/customuser/{self.admin.id}/change/"
        self.assertEqual(self.client.get(change_url).status_code, 200)

    def test_add_regular_user_without_phone(self):
        response = self.client.post(self.add_url, self.add_form_data())
        self.assertEqual(response.status_code, 302)
        user = CustomUser.objects.get(email="new@example.com")
        self.assertFalse(user.is_superuser)
        self.assertIsNone(user.phone_number)

    def test_add_superuser_without_phone_is_rejected(self):
        response = self.client.post(self.add_url, self.add_form_data(is_superuser="on"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone_number", response.context["adminform"].form.errors)
        self.assertFalse(CustomUser.objects.filter(email="new@example.com").exists())

    def test_add_superuser_with_phone(self):
        response = self.client.post(
            self.add_url, self.add_form_data(is_superuser="on", phone_number=GOOD_PHONE)
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(CustomUser.objects.get(email="new@example.com").is_superuser)

    def test_add_user_with_bad_phone_is_rejected(self):
        response = self.client.post(self.add_url, self.add_form_data(phone_number="12345"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone_number", response.context["adminform"].form.errors)
