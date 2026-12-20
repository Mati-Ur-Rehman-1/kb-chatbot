import json
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from django.utils.html import escape
from django.views.decorators.http import require_GET

from companies.models import Companies

TEMPLATE_PATH = Path(__file__).resolve().parent / "widget_template.js"


@require_GET
def widget_js(request, api_key):
    company = Companies.objects.filter(api_key=api_key).first()
    if company is None:
        return HttpResponse("/* invalid api key */", content_type="application/javascript", status=404)

    script = TEMPLATE_PATH.read_text(encoding="utf-8")
    script = script.replace("__API_KEY__", json.dumps(api_key))
    base_url = settings.PUBLIC_BASE_URL or request.build_absolute_uri("/").rstrip("/")
    script = script.replace("__CHAT_URL__", json.dumps(f"{base_url}/chat/"))
    script = script.replace("__HISTORY_URL__", json.dumps(f"{base_url}/conversation-history/"))
    script = script.replace("__COLOR__", company.color)

    response = HttpResponse(script, content_type="application/javascript; charset=utf-8")
    response["Cache-Control"] = "public, max-age=300"
    return response


@require_GET
def widget_demo(request, api_key):
    # a test page, only available while DEBUG is on
    if not settings.DEBUG:
        raise Http404

    company = Companies.objects.filter(api_key=api_key).first()
    if company is None:
        raise Http404

    company_label = f"TEST - {escape(company.company_name)}"

    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Widget demo</title></head>"
        "<body style='font-family: sans-serif; padding: 40px;'>"
        f"<h1>{company_label}</h1><p>The chat button is in the bottom-right corner.</p>"
        f"<script src='/widget/{escape(api_key)}.js' defer></script>"
        "</body></html>"
    )
    return HttpResponse(html)









# <script src="https://yourdomain.com/widget/kjijiuhijsknhvusjsdd.js" defer></script>