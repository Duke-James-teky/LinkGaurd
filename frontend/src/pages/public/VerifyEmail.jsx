import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { MailCheck } from 'lucide-react'
import { Alert, Button } from '../../components/ui'
import { api } from '../../lib/api'

export default function VerifyEmail() {
  const [params] = useSearchParams()
  const token = params.get('token') || ''
  const [state, setState] = useState({ status: token ? 'working' : 'missing', message: '' })
  const started = useRef(false)

  useEffect(() => {
    if (!token || started.current) return
    started.current = true
    let active = true
    api
      .post('/auth/verify-email', { token })
      .then((data) => {
        if (active) setState({ status: 'success', message: data.message })
      })
      .catch((error) => {
        if (active) setState({ status: 'error', message: error.message })
      })
    return () => {
      active = false
    }
  }, [token])

  return (
    <div className="container-page flex min-h-[calc(100vh-4rem)] items-center justify-center py-10 sm:py-16">
      <div className="surface w-full max-w-md p-6 text-center">
        <span className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-accent-400/[0.08] text-accent-300">
          <MailCheck className="h-6 w-6" aria-hidden="true" />
        </span>
        <h1 className="mt-3 text-xl font-semibold text-slate-100">
          {state.status === 'success' ? 'Email verified' : 'Verify your email'}
        </h1>

        {state.status === 'working' ? (
          <p className="mt-2 text-sm text-slate-300">Confirming your verification token…</p>
        ) : null}

        {state.status === 'success' ? (
          <>
            <Alert tone="success" className="mt-4 text-left">{state.message}</Alert>
            <Button as={Link} to="/app/dashboard" className="mt-4 w-full">
              Continue to dashboard
            </Button>
          </>
        ) : null}

        {state.status === 'error' ? (
          <>
            <Alert tone="danger" className="mt-4 text-left">{state.message}</Alert>
            <p className="mt-3 text-sm text-slate-300">
              You can request a new verification email from your profile once signed in.
            </p>
            <Button as={Link} to="/signin" variant="secondary" className="mt-4 w-full">
              Sign in
            </Button>
          </>
        ) : null}

        {state.status === 'missing' ? (
          <>
            <p className="mt-2 text-sm leading-6 text-slate-300">
              This page needs a verification token. Open the link from your email, or sign in and request a new one
              from your profile.
            </p>
            <Button as={Link} to="/signin" className="mt-4 w-full">
              Sign in
            </Button>
          </>
        ) : null}
      </div>
    </div>
  )
}
