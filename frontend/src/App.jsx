import { lazy, Suspense, useEffect } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import PublicLayout from './components/layout/PublicLayout'
import AppLayout from './components/layout/AppLayout'
import AdminLayout from './components/layout/AdminLayout'
import ProtectedRoute from './components/ProtectedRoute'
import CookieConsent from './components/CookieConsent'
import { LoadingBlock } from './components/ui'

import Home from './pages/public/Home'
import About from './pages/public/About'
import HowItWorks from './pages/public/HowItWorks'
import Education from './pages/public/Education'
import Contact from './pages/public/Contact'
import Privacy from './pages/public/Privacy'
import Terms from './pages/public/Terms'
import SignIn from './pages/public/SignIn'
import Register from './pages/public/Register'
import ForgotPassword from './pages/public/ForgotPassword'
import ResetPassword from './pages/public/ResetPassword'
import VerifyEmail from './pages/public/VerifyEmail'
import NotFound from './pages/public/NotFound'

import Dashboard from './pages/app/Dashboard'
import Scanner from './pages/app/Scanner'
import History from './pages/app/History'
import ScanDetail from './pages/app/ScanDetail'
import QrScanner from './pages/app/QrScanner'
import Assistant from './pages/app/Assistant'
import Learn from './pages/app/Learn'
import Lesson from './pages/app/Lesson'
import Quizzes from './pages/app/Quizzes'
import QuizPlay from './pages/app/QuizPlay'
import ThreatWatch from './pages/app/ThreatWatch'
import Notifications from './pages/app/Notifications'
import Profile from './pages/app/Profile'
import Support from './pages/app/Support'
import SupportTicket from './pages/app/SupportTicket'
import Premium from './pages/app/Premium'
import Checkout from './pages/app/Checkout'
import PaymentPending from './pages/app/PaymentPending'
import PaymentCallback from './pages/app/PaymentCallback'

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
    </>
  )
}
