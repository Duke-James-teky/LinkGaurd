import { Navigate, useLocation, Link } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { Button } from './ui'
import { LogoMark } from './Logo'

export function FullPageLoader({ label = 'Loading LinkGuard…' }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-ink-950 px-4">
      <LogoMark size="lg" className="animate-pulse" />
      <p className="text-sm text-slate-500" role="status">
        {label}
      </p>
    </div>
  )
}

export default function ProtectedRoute({ children, admin = false }) {
  const { session, user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <FullPageLoader />
  if (!session) {
    const next = encodeURIComponent(`${location.pathname}${location.search}`)
    return <Navigate to={`/signin?next=${next}`} replace />
  }
  if (admin && user?.role !== 'admin') {
    return (
      <div className="container-page flex min-h-[60vh] flex-col items-center justify-center py-16 text-center">
        <span className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-full bg-red-50 text-red-600">
          <ShieldAlert className="h-6 w-6" aria-hidden="true" />
        </span>
        <h1 className="text-xl font-semibold text-slate-800">Administrator access required</h1>
        <p className="mt-2 max-w-md text-sm text-slate-600">
          This area is restricted to LinkGuard administrators. If you believe you should have access,
          contact the platform owner.
        </p>
        <Button as={Link} to="/app/dashboard" className="mt-6">
          Back to dashboard
        </Button>
      </div>
    )
  }
  return children
}
