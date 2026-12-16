import logging

from celery import shared_task

from .models import Documents

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def process_document_task(self, document_id, extension):
    from .views import process_document
    try:
        process_document(document_id, extension)
    except Exception as exc:
        logger.exception(
            "processing attempt %s failed for document %s",
            self.request.retries + 1,
            document_id,
        )
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            document = Documents.objects.filter(id=document_id).first()
            if document is not None:
                document.status = "failed"
                document.save(update_fields=["status"])