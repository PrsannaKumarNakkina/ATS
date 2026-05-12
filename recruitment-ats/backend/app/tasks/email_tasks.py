from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3, queue="email")
def send_status_email(self, application_id: str, trigger_event: str):
    """Send a templated status email to the candidate for a given application event."""
    try:
        from app.services.email_service import EmailService
        EmailService.send_for_event(application_id=application_id, trigger_event=trigger_event)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))


@celery_app.task(queue="email")
def poll_imap_inbox():
    """Poll the career IMAP inbox and auto-create candidate applications from emails."""
    from app.services.email_service import EmailService
    EmailService.process_inbox()
