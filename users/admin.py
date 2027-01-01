from django.contrib import admin

# Register your models here.
from users.models import CustomUser
from users.forms import CustomUserChangeForm, CustomUserCreationForm
from django.contrib.auth.admin import UserAdmin

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    list_display = ["id", "email", "phone_number", "birthdate", "registration_source", "is_active"]
    ordering = ("email",)
    fieldsets = (
        ("General", {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "registration_source", "last_login", "phone_number", "birthdate", "is_active", "married", "is_staff", "is_superuser")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "phone_number", "birthdate", "password1", "password2", "is_staff", "is_superuser"),
        }),
    )
    readonly_fields = ["married", "last_login"]
    search_fields = ["email", "phone_number"]
    list_filter = ["id"]
    list_editable = ["is_active"]
