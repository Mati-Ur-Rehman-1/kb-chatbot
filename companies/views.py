import json
import secrets
from datetime import timedelta
from functools import wraps

from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from django.conf import settings
from .tasks import send_email_task

from .models import Companies


# ---------- helpers ----------

def get_json(request):
    try:
        data = json.loads(request.body)
    except (ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def company_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        company_id = request.session.get("company_id")
        company = Companies.objects.filter(id=company_id).first() if company_id else None
        if company is None:
            return JsonResponse({"error": "unauthorized"}, status=401)
        request.company = company
        return view(request, *args, **kwargs)
    return wrapper


def approved_required(view):
    @company_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.company.is_approved:
            return JsonResponse({"error": "pending_approval"}, status=403)
        return view(request, *args, **kwargs)
    return wrapper


def super_admin_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "unauthorized"}, status=401)
        if not request.user.is_superuser:
            return JsonResponse({"error": "not_super_admin"}, status=403)
        return view(request, *args, **kwargs)
    return wrapper


# ---------- auth ----------

from django.core.mail import send_mail

@csrf_exempt
@require_POST
def register(request):
    data = get_json(request)
    company_name = data.get("company_name")
    email = data.get("email")
    password = data.get("password")

    if not company_name or not email or not password:
        return JsonResponse({"error": "missing_fields"}, status=400)

    if Companies.objects.filter(email=email).exists():
        return JsonResponse({"error": "email_exists"}, status=409)

    new_company = Companies(company_name=company_name, email=email, api_key=secrets.token_urlsafe(32))
    new_company.set_password(password)
    new_company.save()

    send_email_task.delay(
    "Welcome to KB Chatbot!",
    f"Hi {company_name},\n\nThanks for registering with KB Chatbot. Your account is pending approval.",
    email,
    )

    return JsonResponse({
        "message": "register successfully",
        "company_id": new_company.id,
        "is_approved": new_company.is_approved,
    }, status=201)


@csrf_exempt
@require_POST
def login_view(request):
    data = get_json(request)
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return JsonResponse({"error": "missing_fields"}, status=400)

    admin = User.objects.filter(email__iexact=email, is_superuser=True).first()
    if admin is not None:
        if not admin.check_password(password):
            return JsonResponse({"error": "invalid_credentials"}, status=401)
        request.session.flush()
        login(request, admin, backend="django.contrib.auth.backends.ModelBackend")
        return JsonResponse({"role": "super_admin", "admin_id": admin.id})

    company = Companies.objects.filter(email=email).first()
    if company is None or not company.check_password(password):
        return JsonResponse({"error": "invalid_credentials"}, status=401)

    request.session.flush()
    request.session["company_id"] = company.id
    return JsonResponse({
        "role": "company_owner",
        "company_id": company.id,
        "is_approved": company.is_approved,
        "api_key": company.api_key,
    })


@csrf_exempt
@require_POST
def logout_view(request):
    if not request.user.is_authenticated and not request.session.get("company_id"):
        return JsonResponse({"error": "unauthorized", "message": "Not logged in"}, status=401)
    logout(request)  # clears the whole session
    return JsonResponse({"message": "Logged out"})


@csrf_exempt
@require_POST
def forgot_password(request):
    email = get_json(request).get("email")
    company = Companies.objects.filter(email=email).first() if email else None
    if company is not None:
        company.reset_token = secrets.token_urlsafe(32)
        company.reset_token_expires = timezone.now() + timedelta(hours=1)
        company.save(update_fields=["reset_token", "reset_token_expires"])

        reset_link = f"{settings.FRONTEND_URL}/reset-password?token={company.reset_token}"
        send_email_task.delay(
            "Reset your KB Chatbot password",
            f"Hi {company.company_name},\n\nClick the link below to reset your password:\n\n{reset_link}\n\nThis link expires in 1 hour. If you didn't request this, you can ignore this email.",
            company.email,
        )

    return JsonResponse({"message": "If that email exists, a reset link was sent."})





@require_GET
def check_reset_token(request):
    token = request.GET.get("token")

    company = Companies.objects.filter(
        reset_token=token,
        reset_token_expires__gt=timezone.now(),
    ).first()

    if company is None:
        return JsonResponse({"valid": False}, status=400)

    return JsonResponse({"valid": True})





@csrf_exempt
@require_POST
def reset_password(request):
    data = get_json(request)
    token = data.get("token")
    new_password = data.get("new_password")

    if not token or not new_password:
        return JsonResponse({"error": "invalid_or_expired_token"}, status=400)

    company = Companies.objects.filter(reset_token=token,reset_token_expires__gt=timezone.now(),).first()
    if company is None:
        return JsonResponse({"error": "invalid_or_expired_token"}, status=400)

    company.set_password(new_password)
    company.reset_token = None
    company.reset_token_expires = None
    company.save()
    return JsonResponse({"message": "Password updated successfully"})


@csrf_exempt
@require_POST
@company_required
def change_password(request):
    data = get_json(request)
    current_password = data.get("current_password")
    new_password = data.get("new_password")

    if not current_password or not new_password:
        return JsonResponse({"error": "missing_fields"}, status=400)

    if not request.company.check_password(current_password):
        return JsonResponse({"error": "wrong_current_password"}, status=400)

    request.company.set_password(new_password)
    request.company.save()
    return JsonResponse({"message": "Password changed"})


# ---------- company settings ----------

@csrf_exempt
@require_http_methods(["GET", "PATCH"])
@approved_required
def company_settings(request):
    if request.method == "GET":
        return JsonResponse({
            "company_name": request.company.company_name,
            "email": request.company.email,
            "allowed_domain": request.company.allowed_domain,
            "api_key": request.company.api_key,
            "color": request.company.color,
        })

    data = get_json(request)
    if "allowed_domain" not in data and "color" not in data:
        return JsonResponse({"error": "missing_fields"}, status=400)

    if "allowed_domain" in data:
        domain = (data.get("allowed_domain") or "").strip().lower()
        if not domain or " " in domain or "/" in domain or "." not in domain:
            return JsonResponse({"error": "invalid_domain"}, status=400)
        request.company.allowed_domain = domain

    if "color" in data:
        color = (data.get("color") or "").strip().lower()
        hex_chars = "0123456789abcdef"
        if len(color) != 7 or color[0] != "#" or not all(ch in hex_chars for ch in color[1:]):
            return JsonResponse({"error": "invalid_color"}, status=400)
        request.company.color = color

    request.company.save()
    return JsonResponse({
        "message": "Settings updated",
        "allowed_domain": request.company.allowed_domain,
        "color": request.company.color,
    })

@csrf_exempt
@require_POST
@approved_required
def revoke_api_key(request):
    request.company.api_key = secrets.token_urlsafe(32)
    request.company.save()
    return JsonResponse({
        "message": "API key revoked",
        "api_key": request.company.api_key,
    })

# ---------- super admin ----------

@require_GET
@super_admin_required
def admin_companies(request):
    companies = Companies.objects.all().order_by("-created_at")
    return JsonResponse({"companies": [
        {
            "id": c.id,
            "company_name": c.company_name,
            "email": c.email,
            "is_approved": c.is_approved,
            "allowed_domain": c.allowed_domain,
            "color": c.color,
            "created_at": c.created_at.isoformat(),
        }
        for c in companies
    ]})


@csrf_exempt
@require_http_methods(["PATCH"])
@super_admin_required
def toggle_approval(request):
    data = get_json(request)
    company_id = data.get("company_id")
    is_approved = data.get("is_approved")

    if company_id is None or not isinstance(is_approved, bool):
        return JsonResponse({"error": "missing_fields"}, status=400)

    company = Companies.objects.filter(id=company_id).first()
    if company is None:
        return JsonResponse({"error": "not_found"}, status=404)

    company.is_approved = is_approved
    company.save()
    return JsonResponse({
        "message": "Approval updated",
        "company_id": company.id,
        "is_approved": company.is_approved,
    })