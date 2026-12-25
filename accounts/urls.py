"""Names without a prefix, because Django's own password views look them up."""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import ResetForm, SignInForm

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            redirect_authenticated_user=True, authentication_form=SignInForm
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('become-instructor/', views.BecomeInstructorView.as_view(), name='become_instructor'),
    path('revoke-token/', views.RevokeTokenView.as_view(), name='revoke_token'),
    path('password-change/', views.PasswordChangeView.as_view(), name='password_change'),
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(form_class=ResetForm),
        name='password_reset',
    ),
    path(
        'password-reset/sent/',
        auth_views.PasswordResetDoneView.as_view(),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(),
        name='password_reset_complete',
    ),
]
