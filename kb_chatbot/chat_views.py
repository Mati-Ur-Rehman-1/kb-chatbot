import logging
import uuid
from datetime import timedelta

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET

from companies.models import Companies
from companies.views import get_json
from . import chat_graph
from .models import Conversation

logger = logging.getLogger(__name__)

CONVERSATION_TIMEOUT = timedelta(minutes=20)
MAX_MESSAGE_LENGTH = 1000


def get_conversation(company, conversation_id, *, create=True):
    if conversation_id:
        try:
            conversation = Conversation.objects.filter(
                id=uuid.UUID(str(conversation_id)), company_id=company
            ).first()
        except ValueError:
            conversation = None

        if conversation is not None and conversation.status == "active":
            if timezone.now() - conversation.last_active_at <= CONVERSATION_TIMEOUT:
                conversation.save(update_fields=["last_active_at"])
                return conversation, False
            conversation.status = "expired"
            conversation.save(update_fields=["status", "last_active_at"])

        if not create:
            return None, False

    if not create:
        return None, False
    return Conversation.objects.create(company_id=company), True


@csrf_exempt
@require_POST
def chat(request):
    data = get_json(request)
    api_key = data.get("api_key")
    conversation_id = data.get("conversation_id")
    message = data.get("message")

    if not isinstance(message, str) or not message.strip():
        return JsonResponse({"error": "empty_message"}, status=400)
    message = message.strip()
    if len(message) > MAX_MESSAGE_LENGTH:
        return JsonResponse({"error": "message_too_long"}, status=400)

    company = None
    if isinstance(api_key, str) and api_key:
        company = Companies.objects.filter(api_key=api_key).first()
    if company is None:
        return JsonResponse({"error": "invalid_api_key"}, status=401)
    if not company.is_approved:
        return JsonResponse({"error": "pending_approval"}, status=403)

    if company.allowed_domain:
        origin = request.headers.get("Origin", "")
        allowed = company.allowed_domain.replace("https://", "").replace("http://", "").rstrip("/")
        incoming = origin.replace("https://", "").replace("http://", "").rstrip("/")
        if incoming != allowed:
            return JsonResponse({"error": "origin_not_allowed"}, status=403)

    conversation, _ = get_conversation(company, conversation_id, create=True)

    try:
        reply = chat_graph.ask(conversation.id, company, message)
    except Exception:
        logger.exception("chat failed")
        return JsonResponse({"error": "chat_failed"}, status=500)

    return JsonResponse({"conversation_id": str(conversation.id), "reply": reply})




@require_GET
def conversation_history(request):
    api_key = request.GET.get("api_key")
    conversation_id = request.GET.get("conversation_id")

    company = Companies.objects.filter(api_key=api_key).first() if api_key else None
    if company is None:
        return JsonResponse({"error": "invalid_api_key"}, status=401)
    if not company.is_approved:
        return JsonResponse({"error": "pending_approval"}, status=403)

    conversation, _ = get_conversation(company, conversation_id, create=False)
    if conversation is None:
        return JsonResponse({"conversation_id": None, "messages": []})

    messages = chat_graph.get_history(conversation.id)
    return JsonResponse({"conversation_id": str(conversation.id), "messages": messages})
