from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

from .backends import is_locked

# Seconds before another message to the same account, so nobody can flood an inbox.
RESET_PAUSE = 120
EMAIL_HINT = _('Only used to reset your password.')


class SignInForm(AuthenticationForm):
    def get_invalid_login_error(self):
        if is_locked(self.request, self.cleaned_data.get('username')):
            return forms.ValidationError(
                _('Too many attempts. Wait ten minutes, or reset your password.'), code='locked'
            )
        return super().get_invalid_login_error()


class ResetForm(PasswordResetForm):
    def send_mail(self, subject_template, email_template, context, from_email, to_email, **kwargs):
        # The page looks the same either way, so it does not tell who has an account.
        if cache.add(f'password-reset:{context["user"].pk}', True, RESET_PAUSE):
            super().send_mail(
                subject_template, email_template, context, from_email, to_email, **kwargs
            )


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
