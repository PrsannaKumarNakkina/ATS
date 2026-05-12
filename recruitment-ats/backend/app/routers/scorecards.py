import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.interview import Scorecard, ScorecardCriteria, ScorecardRating, ScorecardTemplate
from app.models.user import User
from app.schemas.interview import RatingOut, ScorecardOut, ScorecardSubmit, VoteTally

router = APIRouter()


async def _scorecard_out(sc: Scorecard, db: AsyncSession) -> ScorecardOut:
    interviewer = await db.get(User, sc.interviewer_id)
    ratings_out = []
    for r in sc.ratings:
        criteria = await db.get(ScorecardCriteria, r.criteria_id)
        ratings_out.append(RatingOut(
            rating_id=r.rating_id,
            criteria_id=r.criteria_id,
            criteria_name=criteria.criteria_name if criteria else None,
            max_score=criteria.max_score if criteria else None,
            score=r.score,
            comments=r.comments,
        ))

    return ScorecardOut(
        scorecard_id=sc.scorecard_id,
        application_id=sc.application_id,
        schedule_id=sc.schedule_id,
        template_id=sc.template_id,
        interviewer_id=sc.interviewer_id,
        interviewer_name=interviewer.full_name if interviewer else None,
        overall_vote=sc.overall_vote,
        overall_notes=sc.overall_notes,
        submitted_at=sc.submitted_at,
        created_at=sc.created_at,
        updated_at=sc.updated_at,
        ratings=ratings_out,
    )


@router.post("", response_model=ScorecardOut, status_code=status.HTTP_201_CREATED)
async def submit_scorecard(
    application_id: uuid.UUID,
    body: ScorecardSubmit,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # One scorecard per interviewer per schedule (or per application if no schedule)
    if body.schedule_id:
        dup_r = await db.execute(
            select(Scorecard).where(
                Scorecard.schedule_id == body.schedule_id,
                Scorecard.interviewer_id == current_user.user_id,
            )
        )
        if dup_r.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Scorecard already submitted for this interview")

    sc = Scorecard(
        application_id=application_id,
        schedule_id=body.schedule_id,
        template_id=body.template_id,
        interviewer_id=current_user.user_id,
        overall_vote=body.overall_vote,
        overall_notes=body.overall_notes,
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(sc)
    await db.flush()

    for r in body.ratings:
        db.add(ScorecardRating(
            scorecard_id=sc.scorecard_id,
            criteria_id=r.criteria_id,
            score=r.score,
            comments=r.comments,
        ))

    await db.commit()
    await db.refresh(sc, ["ratings"])
    return await _scorecard_out(sc, db)


@router.get("/{application_id}", response_model=VoteTally)
async def get_scorecards_for_application(
    application_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = await db.execute(
        select(Scorecard)
        .where(Scorecard.application_id == application_id)
        .options(selectinload(Scorecard.ratings))
    )
    scorecards = rows.scalars().all()

    # Interviewers only see their own scorecard until submitted
    role_name = current_user.role.role_name if current_user.role else ""
    if role_name == "INTERVIEWER":
        scorecards = [s for s in scorecards if s.interviewer_id == current_user.user_id]

    hire = sum(1 for s in scorecards if s.overall_vote == "HIRE")
    no_hire = sum(1 for s in scorecards if s.overall_vote == "NO_HIRE")
    undecided = sum(1 for s in scorecards if s.overall_vote == "UNDECIDED")

    return VoteTally(
        hire=hire,
        no_hire=no_hire,
        undecided=undecided,
        total=len(scorecards),
        scorecards=[await _scorecard_out(s, db) for s in scorecards],
    )
