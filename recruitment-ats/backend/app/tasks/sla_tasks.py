from app.tasks.celery_app import celery_app


@celery_app.task(queue="sla")
def detect_breaches():
    """Scan all active applications for stages that have exceeded their SLA target."""
    from datetime import datetime, timezone
    from sqlalchemy import select
    from app.core.database import SyncSessionLocal
    from app.models.application import Application, ApplicationStageHistory
    from app.models.job import JobPipelineStage
    from app.models.sla import PipelineStageSlaRule, StageSlaBreache

    now = datetime.now(timezone.utc)
    breaches_created = 0

    with SyncSessionLocal() as db:
        # active applications
        apps = db.execute(
            select(Application).where(Application.status_id == 1)  # ACTIVE
        ).scalars().all()

        for app in apps:
            if not app.current_stage_id:
                continue

            stage = db.get(JobPipelineStage, app.current_stage_id)
            if not stage:
                continue

            sla_rule = db.execute(
                select(PipelineStageSlaRule).where(
                    PipelineStageSlaRule.job_pipeline_stage_id == stage.job_stage_id
                )
            ).scalar_one_or_none()
            if not sla_rule:
                continue

            # find when candidate entered this stage
            history = db.execute(
                select(ApplicationStageHistory)
                .where(
                    ApplicationStageHistory.application_id == app.application_id,
                    ApplicationStageHistory.job_stage_id == app.current_stage_id,
                )
                .order_by(ApplicationStageHistory.created_at.asc())
                .limit(1)
            ).scalar_one_or_none()

            if not history:
                continue

            entered_at = history.created_at
            days_in_stage = (now - entered_at).days

            if days_in_stage > sla_rule.target_days:
                # check if already recorded
                existing = db.execute(
                    select(StageSlaBreache).where(
                        StageSlaBreache.application_id == app.application_id,
                        StageSlaBreache.job_pipeline_stage_id == stage.job_stage_id,
                        StageSlaBreache.resolved_at.is_(None),
                    )
                ).scalar_one_or_none()

                if not existing:
                    db.add(StageSlaBreache(
                        application_id=app.application_id,
                        job_pipeline_stage_id=stage.job_stage_id,
                        entered_at=entered_at,
                        breach_detected_at=now,
                        days_overdue=days_in_stage - sla_rule.target_days,
                    ))
                    breaches_created += 1

        db.commit()

    return {"breaches_created": breaches_created}
