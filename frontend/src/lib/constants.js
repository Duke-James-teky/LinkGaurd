export const APP_NAME = 'LinkGuard'

export const RISK_BANDS = [
  { value: 'low', label: 'Low risk (0–19)' },
  { value: 'moderate', label: 'Moderate risk (20–39)' },
  { value: 'suspicious', label: 'Suspicious (40–59)' },
  { value: 'high', label: 'High risk (60–79)' },
  { value: 'critical', label: 'Critical risk (80–100)' },
]

export const VERDICTS = [
  { value: 'no_major_threats', label: 'No Major Threats Detected' },
  { value: 'likely_safe', label: 'Likely Safe' },
  { value: 'suspicious', label: 'Suspicious' },
  { value: 'dangerous', label: 'Dangerous' },
  { value: 'unable_to_determine', label: 'Unable to Determine' },
]

export const SCAN_SORTS = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
  { value: 'risk_desc', label: 'Highest risk' },
  { value: 'risk_asc', label: 'Lowest risk' },
  { value: 'domain', label: 'Domain A–Z' },
]

export const DIFFICULTIES = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
  { value: 'mixed', label: 'Mixed' },
]

export const QUIZ_MODES = [
  { value: 'standard', label: 'Practice quiz' },
  { value: 'daily', label: 'Daily security quiz' },
  { value: 'weekly', label: 'Weekly challenge' },
]

export const FEEDBACK_CATEGORIES = [
  { value: 'bug_report', label: 'Bug Report' },
  { value: 'feature_request', label: 'Feature Request' },
  { value: 'false_positive', label: 'False Positive' },
  { value: 'false_negative', label: 'False Negative' },
  { value: 'general_feedback', label: 'General Feedback' },
  { value: 'account_billing', label: 'Account / Billing' },
  { value: 'other', label: 'Other' },
]

export const TICKET_STATUSES = ['NEW', 'IN_REVIEW', 'WAITING_FOR_USER', 'RESOLVED', 'CLOSED']

export const PLAN_LABELS = {
  free: 'Free',
  trial: 'Premium trial',
  monthly: 'Monthly Premium',
  six_month: 'Six-Month Premium',
  annual: 'Annual Premium',
}

export const QUESTION_STATUSES = ['DRAFT', 'PENDING_REVIEW', 'PUBLISHED', 'ARCHIVED']

export const NAV_LINKS = [
  { to: '/app/dashboard', label: 'Dashboard', icon: 'LayoutDashboard' },
  { to: '/app/scanner', label: 'Link Scanner', icon: 'ScanSearch' },
  { to: '/app/qr', label: 'QR Scanner', icon: 'QrCode' },
  { to: '/app/history', label: 'Scan History', icon: 'History' },
  { to: '/app/learn', label: 'Learn Center', icon: 'GraduationCap' },
  { to: '/app/quizzes', label: 'Quizzes', icon: 'ListChecks' },
  { to: '/app/threats', label: 'Threat Watch', icon: 'Radar' },
  { to: '/app/profile/support', label: 'Support', icon: 'LifeBuoy' },
]
