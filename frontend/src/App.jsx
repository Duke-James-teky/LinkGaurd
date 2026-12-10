import { lazy, Suspense, useEffect } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import PublicLayout from './components/layout/PublicLayout'
import AppLayout from './components/layout/AppLayout'
import AdminLayout from './components/layout/AdminLayout'
import ProtectedRoute from './components/ProtectedRoute'
import CookieConsent from './components/CookieConsent'
import { LoadingBlock } from './components/ui'

const Home = lazy(() => import('./pages/public/Home'))
const About = lazy(() => import('./pages/public/About'))
const HowItWorks = lazy(() => import('./pages/public/HowItWorks'))
const Education = lazy(() => import('./pages/public/Education'))
const Contact = lazy(() => import('./pages/public/Contact'))
const Privacy = lazy(() => import('./pages/public/Privacy'))
const Terms = lazy(() => import('./pages/public/Terms'))
const SignIn = lazy(() => import('./pages/public/SignIn'))
const Register = lazy(() => import('./pages/public/Register'))
const ForgotPassword = lazy(() => import('./pages/public/ForgotPassword'))
const ResetPassword = lazy(() => import('./pages/public/ResetPassword'))
const VerifyEmail = lazy(() => import('./pages/public/VerifyEmail'))
const NotFound = lazy(() => import('./pages/public/NotFound'))

const Dashboard = lazy(() => import('./pages/app/Dashboard'))
const Scanner = lazy(() => import('./pages/app/Scanner'))
const History = lazy(() => import('./pages/app/History'))
const ScanDetail = lazy(() => import('./pages/app/ScanDetail'))
const QrScanner = lazy(() => import('./pages/app/QrScanner'))
const Assistant = lazy(() => import('./pages/app/Assistant'))
const Learn = lazy(() => import('./pages/app/Learn'))
const Lesson = lazy(() => import('./pages/app/Lesson'))
const Quizzes = lazy(() => import('./pages/app/Quizzes'))
const QuizPlay = lazy(() => import('./pages/app/QuizPlay'))
const ThreatWatch = lazy(() => import('./pages/app/ThreatWatch'))
const Notifications = lazy(() => import('./pages/app/Notifications'))
const Profile = lazy(() => import('./pages/app/Profile'))
const Support = lazy(() => import('./pages/app/Support'))
const SupportTicket = lazy(() => import('./pages/app/SupportTicket'))
const Premium = lazy(() => import('./pages/app/Premium'))
const Checkout = lazy(() => import('./pages/app/Checkout'))
const PaymentPending = lazy(() => import('./pages/app/PaymentPending'))
const PaymentCallback = lazy(() => import('./pages/app/PaymentCallback'))

const AdminOverview = lazy(() => import('./pages/admin/Overview'))
const AdminUsers = lazy(() => import('./pages/admin/Users'))
const AdminQuestions = lazy(() => import('./pages/admin/Questions'))
const AdminContent = lazy(() => import('./pages/admin/Content'))
const AdminFeedback = lazy(() => import('./pages/admin/Feedback'))
const AdminPayments = lazy(() => import('./pages/admin/Payments'))
const AdminAudit = lazy(() => import('./pages/admin/Audit'))
const AdminSettings = lazy(() => import('./pages/admin/Settings'))

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])
  return null
}

function AdminSuspense({ children }) {
  return <Suspense fallback={<LoadingBlock label="Loading administration console…" />}>{children}</Suspense>
}

export default function App() {
  return (
    <>
      <ScrollToTop />
      <CookieConsent />
      <Suspense fallback={<LoadingBlock label="Loading LinkGuard…" rows={3} />}>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route index element={<Home />} />
            <Route path="about" element={<About />} />
            <Route path="how-it-works" element={<HowItWorks />} />
            <Route path="education" element={<Education />} />
            <Route path="education/:slug" element={<Education />} />
            <Route path="contact" element={<Contact />} />
            <Route path="privacy" element={<Privacy />} />
            <Route path="terms" element={<Terms />} />
            <Route path="signin" element={<SignIn />} />
            <Route path="register" element={<Register />} />
            <Route path="forgot-password" element={<ForgotPassword />} />
            <Route path="reset-password" element={<ResetPassword />} />
            <Route path="verify-email" element={<VerifyEmail />} />
          </Route>

          <Route
            path="/app"
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="scanner" element={<Scanner />} />
            <Route path="history" element={<History />} />
            <Route path="history/:scanId" element={<ScanDetail />} />
            <Route path="qr" element={<QrScanner />} />
            <Route path="assistant" element={<Assistant />} />
            <Route path="learn" element={<Learn />} />
            <Route path="learn/:slug" element={<Lesson />} />
            <Route path="quizzes" element={<Quizzes />} />
            <Route path="quizzes/:quizId" element={<QuizPlay />} />
            <Route path="threats" element={<ThreatWatch />} />
            <Route path="notifications" element={<Notifications />} />
            <Route path="profile" element={<Profile />} />
            <Route path="profile/support" element={<Support />} />
            <Route path="profile/support/:ticketId" element={<SupportTicket />} />
            <Route path="premium" element={<Premium />} />
            <Route path="premium/checkout" element={<Checkout />} />
            <Route path="premium/pending" element={<PaymentPending />} />
            <Route path="premium/callback" element={<PaymentCallback />} />
          </Route>

          <Route
            path="/admin"
            element={
              <ProtectedRoute admin>
                <AdminLayout />
              </ProtectedRoute>
            }
          >
            <Route
              index
              element={
                <AdminSuspense>
                  <AdminOverview />
                </AdminSuspense>
              }
            />
            <Route
              path="users"
              element={
                <AdminSuspense>
                  <AdminUsers />
                </AdminSuspense>
              }
            />
            <Route
              path="questions"
              element={
                <AdminSuspense>
                  <AdminQuestions />
                </AdminSuspense>
              }
            />
            <Route
              path="content"
              element={
                <AdminSuspense>
                  <AdminContent />
                </AdminSuspense>
              }
            />
            <Route
              path="feedback"
              element={
                <AdminSuspense>
                  <AdminFeedback />
                </AdminSuspense>
              }
            />
            <Route
              path="feedback/:ticketId"
              element={
                <AdminSuspense>
                  <AdminFeedback />
                </AdminSuspense>
              }
            />
            <Route
              path="payments"
              element={
                <AdminSuspense>
                  <AdminPayments />
                </AdminSuspense>
              }
            />
            <Route
              path="audit"
              element={
                <AdminSuspense>
                  <AdminAudit />
                </AdminSuspense>
              }
            />
            <Route
              path="settings"
              element={
                <AdminSuspense>
                  <AdminSettings />
                </AdminSuspense>
              }
            />
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </>
  )
}
