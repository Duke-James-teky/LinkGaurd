"""Import every model so SQLAlchemy can configure all mappers."""
from app.models.audit import AuditLog, SystemSetting
from app.models.education import (
    EducationArticle,
    EducationCategory,
    SecurityTip,
    ThreatUpdate,
    UserTipState,
)
from app.models.feedback import FeedbackAttachment, FeedbackMessage, FeedbackTicket
from app.models.notification import Notification, NotificationPreference
from app.models.quiz import (
    Question,
    QuestionOption,
    QuizAttempt,
    QuizCategory,
    QuizSession,
    UserQuestionHistory,
)
from app.models.scan import (
    DomainIntelligence,
    QrScan,
    RedirectRecord,
    Report,
    Scan,
    ScanFinding,
    ThreatIntelResult,
)
from app.models.subscription import Payment, PaymentWebhookEvent, Subscription
from app.models.user import (
    EmailVerificationToken,
    LearningProgress,
    OnboardingProgress,
    PasswordResetToken,
    PhoneVerificationToken,
    Profile,
    User,
    UserArticleRead,
)

__all__ = [
    "AuditLog",
    "DomainIntelligence",
    "EducationArticle",
    "EducationCategory",
    "EmailVerificationToken",
    "FeedbackAttachment",
    "FeedbackMessage",
    "FeedbackTicket",
    "LearningProgress",
    "Notification",
    "NotificationPreference",
    "OnboardingProgress",
    "PasswordResetToken",
    "Payment",
    "PaymentWebhookEvent",
    "PhoneVerificationToken",
    "Profile",
    "QrScan",
    "Question",
    "QuestionOption",
    "QuizAttempt",
    "QuizCategory",
    "QuizSession",
    "RedirectRecord",
    "Report",
    "Scan",
    "ScanFinding",
    "SecurityTip",
    "Subscription",
    "SystemSetting",
    "ThreatIntelResult",
    "ThreatUpdate",
    "User",
    "UserArticleRead",
    "UserQuestionHistory",
    "UserTipState",
]
