from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.views.generic import UpdateView, View
from rest_framework.authtoken.models import Token

from .forms import ProfileForm
from .instructors import make_instructor


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('profile')

    def get_object(self, queryset=None):
        # A copy: a refused form must not change the name in the page header.
        return User.objects.get(pk=self.request.user.pk)

    def get_context_data(self, **kwargs):
        user = self.request.user
        return super().get_context_data(
            can_become_instructor=settings.INSTRUCTOR_SELF_SIGNUP
            and not user.has_perm('courses.add_course'),
            has_token=Token.objects.filter(user=user).exists(),
            **kwargs,
        )

    def form_valid(self, form):
        messages.success(self.request, _('Your account is saved.'))
        return super().form_valid(form)


class BecomeInstructorView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        if not settings.INSTRUCTOR_SELF_SIGNUP:
            raise Http404
        make_instructor(request.user)
        messages.success(request, _('You can teach now. Create your first course.'))
        return redirect('manage_course_list')


class RevokeTokenView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        Token.objects.filter(user=request.user).delete()
        messages.success(request, _('Apps that used your API token are signed out.'))
        return redirect('profile')


class PasswordChangeView(auth_views.PasswordChangeView):
    success_url = reverse_lazy('profile')

    def form_valid(self, form):
        response = super().form_valid(form)
        Token.objects.filter(user=form.user).delete()
        messages.success(self.request, _('Your password is changed.'))
        return response


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    def form_valid(self, form):
        response = super().form_valid(form)
        Token.objects.filter(user=form.user).delete()
        return response
