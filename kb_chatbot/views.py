import logging

from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from companies.views import approved_required, get_json
from . import services
from .embeddings import embed_documents
from .models import Chunks, Documents
from .tasks import process_document_task
logger = logging.getLogger(__name__)




def process_document(document_id, extension):
    document = Documents.objects.get(id=document_id)

    if extension == "url":
        text = services.clean_text(services.scrape_url(document.source_url))
    else:
        document.file.seek(0)
        text = services.clean_text(services.extract_text(document.file, extension))

    if not text:
        document.status = "failed"
        document.save()
        return

    save_document(document, text)
    document.status = "completed"
    document.save()







def save_document(document, text):               # <-- document is now passed IN, not created here
    chunks = services.split_text(text)             # [A] — same as before
    vectors = embed_documents(chunks)               # [B] — same as before
    with transaction.atomic():
        Chunks.objects.bulk_create([                # [D] — same as before
            Chunks(company_id=document.company_id, Document_id=document, text=chunk, embedding=vector)
            for chunk, vector in zip(chunks, vectors)
        ])
    return document, len(chunks)

# just an alter way to write
#     chunk_objects = [
#     Chunks(
#         company_id=company,
#         Document_id=document,
#         text=chunk,
#         embedding=vector,
#     )
#     for chunk, vector in zip(chunks, vectors, strict=True)
# ]

# Chunks.objects.bulk_create(chunk_objects, batch_size=500)






@csrf_exempt
@require_POST
@approved_required  # session id verify
def upload(request):
    file = request.FILES.get("file")
    if file is None:
        return JsonResponse({"error": "missing_file"}, status=400)

    extension = file.name.rsplit(".", 1)[-1].lower() if "." in file.name else ""
    if extension not in services.ALLOWED_TYPES:
        return JsonResponse({"error": "unsupported_file_type"}, status=400)
    if file.size > services.MAX_FILE_SIZE:
        return JsonResponse({"error": "file_too_large"}, status=400)

    document = Documents.objects.create(
        company_id=request.company,
        file_name=file.name[:255],
        file_type=extension,
        file=file,
    )

    process_document_task.delay(document.id, extension)

    return JsonResponse({
        "document_id": document.id,
        "file_name": document.file_name,
        "status": document.status,
    }, status=201)



@require_GET
@approved_required
def document_status(request, document_id):
    document = Documents.objects.filter(id=document_id, company_id=request.company).first()
    if document is None:
        return JsonResponse({"error": "not_found"}, status=404)

    return JsonResponse({
        "id": document.id,
        "status": document.status,
    })






@csrf_exempt
@require_POST
@approved_required
def replace_document(request, document_id):
    try:
        document = Documents.objects.get(id=document_id, company_id=request.company)
    except Documents.DoesNotExist:
        return JsonResponse({"error": "document_not_found"}, status=404)

    if document.status == "processing":
        return JsonResponse({"error": "document_currently_processing"}, status=400)

    new_file = request.FILES.get("file")
    if new_file is None:
        return JsonResponse({"error": "missing_file"}, status=400)

    extension = new_file.name.rsplit(".", 1)[-1].lower() if "." in new_file.name else ""
    if extension not in services.ALLOWED_TYPES:
        return JsonResponse({"error": "unsupported_file_type"}, status=400)
    if new_file.size > services.MAX_FILE_SIZE:
        return JsonResponse({"error": "file_too_large"}, status=400)

    # delete old chunks tied to this document
    Chunks.objects.filter(Document_id=document).delete()

    # delete old physical file from disk
    if document.file:
        document.file.delete(save=False)

    # attach new file + reset fields
    document.file = new_file
    document.file_name = new_file.name[:255]
    document.file_type = extension
    document.status = "processing"
    document.save()

    process_document_task.delay(document.id, extension)


    return JsonResponse({
        "document_id": document.id,
        "file_name": document.file_name,
        "status": document.status,
    }, status=202)







@csrf_exempt
@require_POST
@approved_required
def add_url(request):
    url = (get_json(request).get("url") or "").strip()
    if not services.is_safe_url(url):
        return JsonResponse({"error": "invalid_url"}, status=400)

    document = Documents.objects.create(
        company_id=request.company,
        file_name=url[:255],
        file_type="url",
        source_url=url,
    )

    process_document_task.delay(document.id, "url")

    return JsonResponse({
        "document_id": document.id,
        "source_url": document.source_url,
        "status": document.status,
    }, status=201)





@require_GET
@approved_required
def list_documents(request):
    documents = Documents.objects.filter(company_id=request.company).order_by("-uploaded_at")
    return JsonResponse({"documents": [
        {
            "id": d.id,
            "file_name": d.file_name,
            "file_type": d.file_type,
            "status": d.status,
            "uploaded_at": d.uploaded_at.isoformat(),
        }
        for d in documents
    ]})








@csrf_exempt
@require_http_methods(["DELETE"])
@approved_required
def delete_document(request, document_id):
    document = Documents.objects.filter(id=document_id, company_id=request.company).first()
    if document is None:
        return JsonResponse({"error": "not_found"}, status=404)

    if document.file:
        document.file.delete(save=False)
    document.delete()  # its chunks are deleted too (CASCADE)
    return JsonResponse({"message": "Document and associated chunks deleted"})