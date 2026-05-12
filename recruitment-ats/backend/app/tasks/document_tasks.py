from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, max_retries=2, queue="documents")
def process_csv_import(self, storage_key: str, job_id: str | None = None, created_by: str | None = None):
    """Parse a CSV file and bulk-create candidates + optionally applications for the given job."""
    try:
        import csv
        import uuid
        from pathlib import Path

        from app.core.config import settings
        from app.core.database import SyncSessionLocal

        file_path = Path(settings.upload_dir) / storage_key

        with open(file_path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        created = 0
        skipped = 0

        with SyncSessionLocal() as db:
            from sqlalchemy import select
            from app.models.candidate import Candidate
            from app.models.application import Application, ApplicationStageHistory
            from app.models.job import Job, JobPipelineStage

            job = db.get(Job, uuid.UUID(job_id)) if job_id else None

            for row in rows:
                email = (row.get("email") or "").strip().lower()
                if not email:
                    skipped += 1
                    continue

                c = db.execute(select(Candidate).where(Candidate.email == email)).scalar_one_or_none()
                if not c:
                    c = Candidate(
                        first_name=(row.get("first_name") or "").strip(),
                        last_name=(row.get("last_name") or "").strip(),
                        email=email,
                        phone=(row.get("phone") or "").strip() or None,
                        linkedin_url=(row.get("linkedin_url") or "").strip() or None,
                        source_id=2,  # CSV_IMPORT
                        created_by=uuid.UUID(created_by) if created_by else None,
                    )
                    db.add(c)
                    db.flush()
                    created += 1

                if job:
                    dup = db.execute(
                        select(Application).where(
                            Application.candidate_id == c.candidate_id,
                            Application.job_id == job.job_id,
                        )
                    ).scalar_one_or_none()
                    if not dup:
                        first_stage = db.execute(
                            select(JobPipelineStage)
                            .where(JobPipelineStage.job_id == job.job_id, JobPipelineStage.is_active.is_(True))
                            .order_by(JobPipelineStage.sequence_order)
                            .limit(1)
                        ).scalar_one_or_none()

                        app = Application(
                            candidate_id=c.candidate_id,
                            job_id=job.job_id,
                            current_stage_id=first_stage.job_stage_id if first_stage else None,
                            status_id=1,  # ACTIVE
                            created_by=uuid.UUID(created_by) if created_by else None,
                        )
                        db.add(app)
                        db.flush()

                        if first_stage:
                            db.add(ApplicationStageHistory(
                                application_id=app.application_id,
                                job_stage_id=first_stage.job_stage_id,
                                status="IN_PROGRESS",
                                moved_by=uuid.UUID(created_by) if created_by else uuid.uuid4(),
                            ))

            db.commit()

        return {"created": created, "skipped": skipped, "total": len(rows)}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


@celery_app.task(queue="documents")
def parse_resume(storage_key: str, candidate_id: str):
    """Extract text from an uploaded resume PDF and store on the candidate record."""
    import uuid
    from pathlib import Path
    from app.core.config import settings
    from app.core.database import SyncSessionLocal
    from app.services.resume_parser import extract_text

    file_path = Path(settings.upload_dir) / storage_key
    text = extract_text(file_path)
    if not text:
        return

    with SyncSessionLocal() as db:
        from app.models.candidate import Candidate
        c = db.get(Candidate, uuid.UUID(candidate_id))
        if c:
            c.resume_text = text
            db.commit()
