import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.exam import ExamAnswer, ExamAttempt, ExamQuestion, ExamQuestionBank, ExamQuestionOption
from app.models.lookup import ExamStatus, QuestionType
from app.models.user import User
from app.schemas.exam import (
    AttemptOut, BankCreate, BankOut, BankUpdate, ExamSubmit, PortalAttemptOut,
    PortalOptionOut, PortalQuestionOut, QuestionOut, OptionOut, ScoreAnswerRequest, SendExamRequest,
)
from app.services import activity_service

router = APIRouter()


# ── Helpers ──────────────────────────────────────────────────────────────────

async def _bank_out(bank: ExamQuestionBank, db: AsyncSession, include_answers: bool = True) -> BankOut:
    questions = []
    for q in sorted(bank.questions, key=lambda x: x.sequence_order):
        qtype = await db.get(QuestionType, q.type_id)
        opts = [
            OptionOut(
                option_id=o.option_id,
                option_text=o.option_text,
                sequence_order=o.sequence_order,
                is_correct=o.is_correct if include_answers else False,
            )
            for o in sorted(q.options, key=lambda x: x.sequence_order)
        ]
        questions.append(QuestionOut(
            question_id=q.question_id,
            type_id=q.type_id,
            type_name=qtype.type_name if qtype else None,
            question_text=q.question_text,
            max_points=float(q.max_points),
            sequence_order=q.sequence_order,
            options=opts,
        ))

    return BankOut(
        bank_id=bank.bank_id,
        job_id=bank.job_id,
        title=bank.title,
        description=bank.description,
        time_limit_mins=bank.time_limit_mins,
        pass_score=float(bank.pass_score) if bank.pass_score is not None else None,
        created_by=bank.created_by,
        created_at=bank.created_at,
        updated_at=bank.updated_at,
        questions=questions,
        question_count=len(questions),
    )


# ── Question Banks ────────────────────────────────────────────────────────────

@router.get("/banks", response_model=list[BankOut])
async def list_banks(
    job_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(ExamQuestionBank).options(selectinload(ExamQuestionBank.questions).selectinload(ExamQuestion.options))
    if job_id:
        q = q.where(ExamQuestionBank.job_id == job_id)
    rows = await db.execute(q.order_by(ExamQuestionBank.created_at.desc()))
    banks = rows.scalars().all()
    return [await _bank_out(b, db) for b in banks]


@router.post("/banks", response_model=BankOut, status_code=status.HTTP_201_CREATED)
async def create_bank(
    body: BankCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    bank = ExamQuestionBank(
        title=body.title,
        description=body.description,
        time_limit_mins=body.time_limit_mins,
        pass_score=body.pass_score,
        job_id=body.job_id,
        created_by=current_user.user_id,
    )
    db.add(bank)
    await db.flush()

    for q in body.questions:
        question = ExamQuestion(
            bank_id=bank.bank_id,
            type_id=q.type_id,
            question_text=q.question_text,
            max_points=q.max_points,
            sequence_order=q.sequence_order,
        )
        db.add(question)
        await db.flush()
        for opt in q.options:
            db.add(ExamQuestionOption(
                question_id=question.question_id,
                option_text=opt.option_text,
                is_correct=opt.is_correct,
                sequence_order=opt.sequence_order,
            ))

    await db.commit()
    await db.refresh(bank, ["questions"])
    for q in bank.questions:
        await db.refresh(q, ["options"])
    return await _bank_out(bank, db)


@router.get("/banks/{bank_id}", response_model=BankOut)
async def get_bank(
    bank_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ExamQuestionBank)
        .where(ExamQuestionBank.bank_id == bank_id)
        .options(selectinload(ExamQuestionBank.questions).selectinload(ExamQuestion.options))
    )
    bank = result.scalar_one_or_none()
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
    return await _bank_out(bank, db)


@router.patch("/banks/{bank_id}", response_model=BankOut)
async def update_bank(
    bank_id: uuid.UUID,
    body: BankUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    result = await db.execute(
        select(ExamQuestionBank)
        .where(ExamQuestionBank.bank_id == bank_id)
        .options(selectinload(ExamQuestionBank.questions).selectinload(ExamQuestion.options))
    )
    bank = result.scalar_one_or_none()
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(bank, field, value)
    await db.commit()
    await db.refresh(bank, ["questions"])
    return await _bank_out(bank, db)


@router.delete("/banks/{bank_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bank(
    bank_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "HR")),
):
    bank = await db.get(ExamQuestionBank, bank_id)
    if not bank:
        raise HTTPException(status_code=404, detail="Bank not found")
    await db.delete(bank)
    await db.commit()


# ── Send exam link ────────────────────────────────────────────────────────────

@router.post("/send", response_model=AttemptOut, status_code=status.HTTP_201_CREATED)
async def send_exam(
    body: SendExamRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    # check for existing attempt
    dup_r = await db.execute(
        select(ExamAttempt).where(
            ExamAttempt.application_id == body.application_id,
            ExamAttempt.bank_id == body.bank_id,
        )
    )
    dup = dup_r.scalar_one_or_none()
    if dup:
        raise HTTPException(status_code=409, detail="Exam already sent for this application and bank")

    expires_at = datetime.now(timezone.utc) + timedelta(hours=body.expires_hours)

    attempt = ExamAttempt(
        application_id=body.application_id,
        bank_id=body.bank_id,
        status_id=1,  # PENDING
        expires_at=expires_at,
        sent_by=current_user.user_id,
    )
    db.add(attempt)

    await activity_service.log_event(
        db,
        entity_type="EXAM",
        entity_id=body.application_id,
        event_type="EXAM_SENT",
        actor_id=current_user.user_id,
        payload={"bank_id": str(body.bank_id)},
    )

    await db.commit()
    await db.refresh(attempt)

    exam_status = await db.get(ExamStatus, attempt.status_id)
    out = AttemptOut.model_validate(attempt)
    out.status_name = exam_status.status_name if exam_status else None
    return out


@router.get("/attempts", response_model=list[AttemptOut])
async def list_attempts(
    application_id: uuid.UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(ExamAttempt)
    if application_id:
        q = q.where(ExamAttempt.application_id == application_id)
    rows = await db.execute(q.order_by(ExamAttempt.created_at.desc()))
    attempts = rows.scalars().all()
    result = []
    for a in attempts:
        exam_status = await db.get(ExamStatus, a.status_id)
        out = AttemptOut.model_validate(a)
        out.status_name = exam_status.status_name if exam_status else None
        result.append(out)
    return result


@router.post("/answers/{answer_id}/score", response_model=dict)
async def score_subjective_answer(
    answer_id: uuid.UUID,
    body: ScoreAnswerRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "HR", "RECRUITER")),
):
    answer = await db.get(ExamAnswer, answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="Answer not found")
    answer.score_awarded = body.score_awarded
    answer.is_correct = body.is_correct
    answer.reviewed_by = current_user.user_id
    answer.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "scored"}


# ── Public exam portal (no auth) ─────────────────────────────────────────────

@router.get("/portal/{token}", response_model=PortalAttemptOut)
async def get_exam_portal(token: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ExamAttempt)
        .where(ExamAttempt.token == token)
        .options(
            selectinload(ExamAttempt.bank).selectinload(ExamQuestionBank.questions).selectinload(ExamQuestion.options)
        )
    )
    attempt = result.scalar_one_or_none()
    if not attempt:
        raise HTTPException(status_code=404, detail="Exam link not found")

    now = datetime.now(timezone.utc)
    if attempt.expires_at < now:
        raise HTTPException(status_code=410, detail="Exam link has expired")
    if attempt.completed_at:
        raise HTTPException(status_code=409, detail="Exam already completed")

    # Start the attempt if not started
    if not attempt.started_at:
        attempt.started_at = now
        attempt.status_id = 2  # IN_PROGRESS
        await db.commit()

    questions = [
        PortalQuestionOut(
            question_id=q.question_id,
            type_id=q.type_id,
            question_text=q.question_text,
            max_points=float(q.max_points),
            sequence_order=q.sequence_order,
            options=[
                PortalOptionOut(
                    option_id=o.option_id,
                    option_text=o.option_text,
                    sequence_order=o.sequence_order,
                )
                for o in sorted(q.options, key=lambda x: x.sequence_order)
            ],
        )
        for q in sorted(attempt.bank.questions, key=lambda x: x.sequence_order)
    ]

    return PortalAttemptOut(
        attempt_id=attempt.attempt_id,
        bank_title=attempt.bank.title,
        time_limit_mins=attempt.bank.time_limit_mins,
        expires_at=attempt.expires_at,
        started_at=attempt.started_at,
        completed_at=attempt.completed_at,
        questions=questions,
    )


@router.post("/portal/{token}/submit")
async def submit_exam(token: uuid.UUID, body: ExamSubmit, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ExamAttempt)
        .where(ExamAttempt.token == token)
        .options(selectinload(ExamAttempt.bank).selectinload(ExamQuestionBank.questions).selectinload(ExamQuestion.options))
    )
    attempt = result.scalar_one_or_none()
    if not attempt:
        raise HTTPException(status_code=404, detail="Exam link not found")
    if attempt.completed_at:
        raise HTTPException(status_code=409, detail="Exam already submitted")
    if attempt.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=410, detail="Exam link has expired")

    now = datetime.now(timezone.utc)
    total_score = 0.0
    max_score = 0.0

    questions_by_id = {q.question_id: q for q in attempt.bank.questions}
    options_by_id = {o.option_id: o for q in attempt.bank.questions for o in q.options}

    for answer_in in body.answers:
        question = questions_by_id.get(answer_in.question_id)
        if not question:
            continue

        max_score += float(question.max_points)

        is_correct = None
        score_awarded = None

        if question.type_id == 1:  # MCQ — auto-grade
            selected = options_by_id.get(answer_in.selected_option_id) if answer_in.selected_option_id else None
            if selected and selected.is_correct:
                is_correct = True
                score_awarded = float(question.max_points)
            else:
                is_correct = False
                score_awarded = 0.0
            total_score += score_awarded

        db.add(ExamAnswer(
            attempt_id=attempt.attempt_id,
            question_id=answer_in.question_id,
            selected_option_id=answer_in.selected_option_id,
            text_answer=answer_in.text_answer,
            is_correct=is_correct,
            score_awarded=score_awarded,
        ))

    attempt.completed_at = now
    attempt.status_id = 3  # COMPLETED
    attempt.total_score = total_score
    attempt.max_score = max_score

    await db.commit()
    return {"status": "submitted", "total_score": total_score, "max_score": max_score}
