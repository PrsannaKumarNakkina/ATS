"""
Seed script — run once after the initial migration:
  python -m app.migrations.seed
"""
import os

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

DATABASE_SYNC_URL = os.getenv("DATABASE_SYNC_URL", "postgresql://ats_user:ats_pass@localhost:5432/ats_db")


def seed(session: Session) -> None:
    session.execute(text("""
        INSERT INTO roles (role_name, description) VALUES
          ('ADMIN',          'Full system access'),
          ('HR',             'Manages jobs, candidates, pipeline'),
          ('RECRUITER',      'Manages candidates and pipeline'),
          ('HIRING_MANAGER', 'Views and gives feedback on candidates in their department'),
          ('INTERVIEWER',    'Fills scorecards for assigned interviews')
        ON CONFLICT (role_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO job_types (type_name) VALUES
          ('Full-time'), ('Part-time'), ('Contract'), ('Internship'), ('Freelance')
        ON CONFLICT (type_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO employment_levels (level_name, sort_order) VALUES
          ('Intern', 1), ('Junior', 2), ('Mid', 3), ('Senior', 4),
          ('Lead', 5), ('Manager', 6), ('Director', 7)
        ON CONFLICT (level_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO pipeline_stage_types (stage_name, default_sequence, is_terminal) VALUES
          ('Screening',           1, FALSE),
          ('Exam',                2, FALSE),
          ('HR Screen',           3, FALSE),
          ('Technical Interview', 4, FALSE),
          ('Offer',               5, FALSE),
          ('Onboarding',          6, FALSE),
          ('Rejected',            7, TRUE),
          ('Withdrawn',           8, TRUE)
        ON CONFLICT (stage_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO candidate_sources (source_name) VALUES
          ('EMAIL'), ('CSV_IMPORT'), ('MANUAL'), ('CAREER_PAGE'), ('REFERRAL')
        ON CONFLICT (source_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO question_types (type_name) VALUES
          ('MCQ'), ('SUBJECTIVE'), ('CODING')
        ON CONFLICT (type_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO application_statuses (status_name) VALUES
          ('ACTIVE'), ('HIRED'), ('REJECTED'), ('WITHDRAWN'), ('ON_HOLD')
        ON CONFLICT (status_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO exam_statuses (status_name) VALUES
          ('PENDING'), ('IN_PROGRESS'), ('COMPLETED'), ('EXPIRED')
        ON CONFLICT (status_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO offer_statuses (status_name) VALUES
          ('DRAFT'), ('SENT'), ('ACCEPTED'), ('REJECTED'), ('NEGOTIATING'), ('REVOKED')
        ON CONFLICT (status_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO interview_statuses (status_name) VALUES
          ('SCHEDULED'), ('COMPLETED'), ('CANCELLED'), ('RESCHEDULED')
        ON CONFLICT (status_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO notification_types (type_name, description) VALUES
          ('STAGE_ADVANCED',    'Candidate moved to next pipeline stage'),
          ('INTERVIEW_SCHEDULED','Interview scheduled or updated'),
          ('SCORECARD_PENDING', 'Interviewer has a pending scorecard to fill'),
          ('EXAM_SUBMITTED',    'Candidate submitted an exam'),
          ('SLA_BREACH',        'Pipeline stage SLA breached'),
          ('OFFER_RESPONDED',   'Candidate responded to offer')
        ON CONFLICT (type_name) DO NOTHING;
    """))

    session.execute(text("""
        INSERT INTO rejection_reasons (category, description) VALUES
          ('SKILLS',      'Insufficient technical skills'),
          ('EXPERIENCE',  'Not enough relevant experience'),
          ('CULTURE',     'Culture or values mismatch'),
          ('SALARY',      'Salary expectations not aligned'),
          ('WITHDREW',    'Candidate withdrew application'),
          ('NO_SHOW',     'Candidate did not attend interview'),
          ('OTHER',       'Other reason')
        ON CONFLICT DO NOTHING;
    """))

    session.commit()
    print("✓ Seed data inserted successfully.")


if __name__ == "__main__":
    engine = create_engine(DATABASE_SYNC_URL)
    with Session(engine) as session:
        seed(session)
