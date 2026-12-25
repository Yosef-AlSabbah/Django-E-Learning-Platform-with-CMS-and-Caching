from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def redis_check(app_configs, **kwargs):
    if settings.REDIS_URL:
        return []
    return [
        Warning(
            'REDIS_URL is not set, so the cache and chat only work inside one process.',
            hint='Set REDIS_URL before running more than one server process.',
            id='educa.W001',
        )
    ]
