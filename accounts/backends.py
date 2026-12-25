"""Slow down password guessing on every way in: the site, the admin and the API."""

import hashlib

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.dispatch import receiver

MAX_FAILURES = 10
WINDOW = 10 * 60


def client_address(request):
    """The visitor's address. Behind a proxy, the one the proxy added last:
    anything before it was written by the visitor."""
    if settings.BEHIND_PROXY:
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '').rpartition(',')[2].strip()
        if forwarded:
            return forwarded
    return request.META.get('REMOTE_ADDR', '')


def _key(request, username):
    # Counted per address and name, so nobody can lock out someone else.
    who = f'{client_address(request)}|{str(username).casefold()}'
    return f'login-failures:{hashlib.sha256(who.encode()).hexdigest()}'


def is_locked(request, username):
    return request is not None and cache.get(_key(request, username), 0) >= MAX_FAILURES


class LimitedModelBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is not None and is_locked(request, username):
            raise PermissionDenied
        return super().authenticate(request, username=username, password=password, **kwargs)


@receiver(user_login_failed)
def count_failure(credentials, request=None, **kwargs):
    username = credentials.get('username')
    if request is None or username is None or is_locked(request, username):
        return
    key = _key(request, username)
    if not cache.add(key, 1, WINDOW):
        try:
            cache.incr(key)
        except ValueError:  # it expired in between
            cache.set(key, 1, WINDOW)


@receiver(user_logged_in)
def forget_failures(request, user, **kwargs):
    if request is not None:
        cache.delete(_key(request, user.get_username()))
