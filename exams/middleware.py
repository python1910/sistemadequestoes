from datetime import date, timedelta
from django.conf import settings
from django.shortcuts import redirect


class QuestionLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.session.session_key:
            request.session.create()

        request.session.set_expiry(settings.COOKIE_DURATION_DAYS * 24 * 60 * 60)

        response = self.get_response(request)
        return response
