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
