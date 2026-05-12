# Import all models so Alembic can discover them
from app.models.lookup import (  # noqa: F401
    Role, Department, JobType, EmploymentLevel, PipelineStageType,
    CandidateSource, RejectionReason, Skill, QuestionType,
    ApplicationStatus, ExamStatus, OfferStatus, InterviewStatus, NotificationType,
)
from app.models.user import User  # noqa: F401
from app.models.auth import UserSession, PasswordResetToken, LoginHistory  # noqa: F401
from app.models.organization import Organization, SystemConfiguration, SmtpConfiguration  # noqa: F401
from app.models.job import Job, JobSkill, JobPipelineStage, JobTag  # noqa: F401
from app.models.candidate import (  # noqa: F401
    Candidate, CandidateSkill, CandidateTag, CandidateDocument,
    CandidateComment, ConsentRecord,
)
from app.models.application import Application, ApplicationStageHistory  # noqa: F401
from app.models.activity import ActivityFeed  # noqa: F401
from app.models.exam import (  # noqa: F401
    ExamQuestionBank, ExamQuestion, ExamQuestionOption, ExamAttempt, ExamAnswer,
)
from app.models.interview import (  # noqa: F401
    InterviewSchedule, InterviewPanelist,
    ScorecardTemplate, ScorecardCriteria, Scorecard, ScorecardRating,
)
from app.models.offer import Offer, OfferRevision  # noqa: F401
from app.models.onboarding import (  # noqa: F401
    OnboardingTemplate, OnboardingTemplateItem, OnboardingProgress,
)
from app.models.sla import PipelineStageSlaRule, StageSlaBreache  # noqa: F401
from app.models.template import PipelineTemplate, PipelineTemplateStage, JobTemplate  # noqa: F401
from app.models.communication import (  # noqa: F401
    EmailTemplate, EmailLog, EmailInbox, EmailAttachment, Notification, Tag,
)
from app.models.audit import AuditLog  # noqa: F401
