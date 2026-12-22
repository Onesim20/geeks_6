from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from users.models import CustomUser


# Стандартные формы админки привязаны к модели User и полю username.
# Эти формы работают с CustomUser, где логином служит email.
class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("email", "phone_number")


class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = CustomUser
        fields = "__all__"
