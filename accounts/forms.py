from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _

from .backends import is_locked

EMAIL_HINT = _('Only used to reset your password.')


class SignInForm(AuthenticationForm):
    def get_invalid_login_error(self):
        if is_locked(self.request, self.cleaned_data.get('username')):
            return forms.ValidationError(
                _('Too many attempts. Wait ten minutes, or reset your password.'), code='locked'
            )
        return super().get_invalid_login_error()


class RegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        help_texts = {'email': EMAIL_HINT}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = _('Letters, digits and @ . + - _')
        self.fields['first_name'].help_text = _('Shown to your class and on certificates.')


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        help_texts = {'email': EMAIL_HINT}
