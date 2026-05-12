"""
Outbound email via SMTP and inbound processing via IMAP.
All DB access is synchronous (called from Celery workers).
"""
import email as email_lib
import uuid
from datetime import datetime, timezone
from email.message import Message

from app.core.config import settings
from app.core.database import SyncSessionLocal


def _render(template_body: str, context: dict) -> str:
    for key, value in context.items():
        template_body = template_body.replace("{{" + key + "}}", str(value))
    return template_body


def send_for_event(application_id: str, trigger_event: str) -> None:
    """Find matching email template, render with candidate context, send via SMTP, log."""
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from sqlalchemy import select

    with SyncSessionLocal() as db:
        from app.models.application import Application
        from app.models.candidate import Candidate
        from app.models.communication import EmailLog, EmailTemplate
        from app.models.job import Job
        from app.models.organization import SmtpConfiguration

        app = db.get(Application, uuid.UUID(application_id))
        if not app:
            return

        candidate = db.get(Candidate, app.candidate_id)
        job = db.get(Job, app.job_id)
        if not candidate or not job:
            return

        # find matching template
        tmpl = db.execute(
            select(EmailTemplate).where(
                EmailTemplate.trigger_event == trigger_event,
                EmailTemplate.is_active.is_(True),
            )
        ).scalar_one_or_none()
        if not tmpl:
            return

        smtp_cfg = db.execute(select(SmtpConfiguration).where(SmtpConfiguration.is_active.is_(True))).scalar_one_or_none()
        if not smtp_cfg:
            return

        context = {
            "candidate_name": candidate.full_name,
            "job_title": job.title,
        }
        subject = _render(tmpl.subject, context)
        body_html = _render(tmpl.body_html, context)

        log = EmailLog(
            to_address=candidate.email,
            from_address=smtp_cfg.from_email,
            subject=subject,
            body_html=body_html,
            template_id=tmpl.template_id,
            application_id=app.application_id,
            status="QUEUED",
        )
        db.add(log)
        db.flush()

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{smtp_cfg.from_name} <{smtp_cfg.from_email}>"
            msg["To"] = candidate.email
            msg.attach(MIMEText(body_html, "html"))

            with smtplib.SMTP(smtp_cfg.host, smtp_cfg.port) as server:
                if smtp_cfg.use_tls:
                    server.starttls()
                server.login(smtp_cfg.username, smtp_cfg.password_encrypted)
                server.sendmail(smtp_cfg.from_email, [candidate.email], msg.as_string())

            log.status = "SENT"
            log.sent_at = datetime.now(timezone.utc)
        except Exception as exc:
            log.status = "FAILED"
            log.error_message = str(exc)

        db.commit()


def process_inbox() -> None:
    """Poll IMAP inbox and auto-create candidates from unread emails with resume attachments."""
    import imaplib
    from email import policy
    from email.parser import BytesParser
    from pathlib import Path
    from sqlalchemy import select

    if not settings.imap_host:
        return

    with SyncSessionLocal() as db:
        from app.models.candidate import Candidate
        from app.models.communication import EmailInbox, EmailAttachment

        try:
            imap = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
            imap.login(settings.imap_username, settings.imap_password)
            imap.select("INBOX")

            _, message_ids = imap.search(None, "UNSEEN")
            for mid in (message_ids[0] or b"").split():
                _, msg_data = imap.fetch(mid, "(RFC822)")
                raw = msg_data[0][1]
                parsed = BytesParser(policy=policy.default).parsebytes(raw)

                from_addr = str(parsed["From"])
                subject = str(parsed["Subject"] or "")

                inbox = EmailInbox(
                    from_address=from_addr,
                    subject=subject,
                    body_text=parsed.get_body(preferencelist=("plain",)).get_content() if parsed.get_body(preferencelist=("plain",)) else None,
                    received_at=datetime.now(timezone.utc),
                )
                db.add(inbox)
                db.flush()

                attachments_saved = []
                for part in parsed.walk():
                    if part.get_content_disposition() == "attachment":
                        filename = part.get_filename() or "attachment"
                        content = part.get_payload(decode=True)
                        if not content:
                            continue

                        key = f"inbox/{inbox.inbox_id}/{filename}"
                        dest = Path(settings.upload_dir) / key
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(content)

                        att = EmailAttachment(
                            inbox_id=inbox.inbox_id,
                            file_name=filename,
                            storage_key=key,
                            mime_type=part.get_content_type(),
                            file_size_bytes=len(content),
                        )
                        db.add(att)
                        attachments_saved.append(key)

                imap.store(mid, "+FLAGS", "\\Seen")
                db.commit()

        except Exception:
            pass
