from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

class MyUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email") # Password fields are added by the parent class