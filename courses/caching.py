"""Catalogue caching.

Every cached catalogue entry carries a version number in its key. Changing a
subject, course or module bumps the version (see ``courses/signals.py``), so
readers never see an out-of-date catalogue and old entries simply expire.
"""

import time

from django.core.cache import cache

VERSION_KEY = 'catalogue:version'
TIMEOUT = 60 * 15


def catalogue_version():
    version = cache.get(VERSION_KEY)
    if version is None:
        version = time.time_ns()
        cache.set(VERSION_KEY, version, None)
    return version


def invalidate_catalogue(**kwargs):
    cache.set(VERSION_KEY, time.time_ns(), None)


def cached_catalogue(name, build):
    """Return the cached result of ``build()``, computing it when missing.

    ``build`` must return evaluated data (a list, not a lazy queryset).
    """
    key = f'catalogue:{catalogue_version()}:{name}'
    value = cache.get(key)
    if value is None:
        value = build()
        cache.set(key, value, TIMEOUT)
    return value
