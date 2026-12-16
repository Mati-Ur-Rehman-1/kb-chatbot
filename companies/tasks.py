from celery import shared_task
from django.core.mail import send_mail


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def send_email_task(self, subject, message, recipient_email):
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=None,
            recipient_list=[recipient_email],
        )
    except Exception as exc:
        raise self.retry(exc=exc)