from django.conf import settings


class SimpleCORSMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get("Origin")
        if request.method == "OPTIONS" and origin:
            response = self.get_response(request)
            if response.status_code == 405:
                from django.http import HttpResponse

                response = HttpResponse(status=200)
        else:
            response = self.get_response(request)

        if not origin:
            return response

        allowed_origins = set(getattr(settings, "CORS_ALLOWED_ORIGINS", []))
        allow_all = getattr(settings, "CORS_ALLOW_ALL_ORIGINS", False)
        if allow_all or origin in allowed_origins:
            response["Access-Control-Allow-Origin"] = origin
            response["Vary"] = "Origin"
            response["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
            response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
            if getattr(settings, "CORS_ALLOW_CREDENTIALS", False):
                response["Access-Control-Allow-Credentials"] = "true"
        return response
