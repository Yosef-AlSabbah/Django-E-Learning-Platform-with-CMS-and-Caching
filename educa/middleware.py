from django.conf import settings
from django.middleware.gzip import GZipMiddleware


class CompressPagesMiddleware(GZipMiddleware):
    """Compress pages and API answers, but not uploads.

    Uploads are streamed, are mostly compressed already, and need their
    Content-Length for the browser to show how long a download takes.
    """

    def process_response(self, request, response):
        if response.streaming:
            return response
        return super().process_response(request, response)


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.policy = '; '.join(
            f'{name} {value}' for name, value in settings.CONTENT_SECURITY_POLICY.items()
        )

    def __call__(self, request):
        response = self.get_response(request)
        # Django's debug pages need their own inline scripts.
        if not (settings.DEBUG and response.status_code >= 400):
            response.headers.setdefault('Content-Security-Policy', self.policy)
        return response
