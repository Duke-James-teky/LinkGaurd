import { useCallback, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { CheckCircle2, Eye, EyeOff, ShieldCheck } from 'lucide-react'
import { Alert, Button, Field, Input } from '../../components/ui'
import GoogleAuthButton from '../../components/GoogleAuthButton'
import { LogoMark } from '../../components/Logo'
import ShieldOrb from '../../components/ShieldOrb'
import { useAuth } from '../../context/AuthContext'

export default function SignIn() {
  const { login, loginWithGoogle, session, loading } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [params] = useSearchParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [googleSubmitting, setGoogleSubmitting] = useState(false)

  const next = params.get('next') || '/app/dashboard'

  const handleGoogle = useCallback(
    async (credential) => {
      setError('')
      setGoogleSubmitting(true)
      try {
        await loginWithGoogle(credential)
        navigate(next, { replace: true })
      } catch (err) {
        setError(
          err.status === 0
            ? 'Google sign-in could not reach LinkGuard. Check your connection and try again.'
            : err.message || 'Google sign-in failed. Please try again.',
        )
      } finally {
        setGoogleSubmitting(false)
      }
    },
    [loginWithGoogle, navigate, next],
  )

  if (!loading && session) return <Navigate to={next} replace />

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email.trim(), password)
      navigate(next, { replace: true })
    } catch (err) {
      setError(err.message || 'Sign in failed.')
      if (err.details?.fields) {
        const first = Object.values(err.details.fields)[0]
        if (first) setError(String(first))
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="container-page flex min-h-[calc(100vh-4rem)] items-center justify-center py-10 sm:py-16">
      <div className="grid w-full max-w-4xl gap-8 lg:grid-cols-[1fr_1fr] lg:items-center">
        <div className="relative hidden lg:block">
          <ShieldOrb compact />
          <div className="mt-2 text-center">
            <p className="font-display text-lg font-semibold text-strong">One workspace for link safety.</p>
            <ul className="mt-4 space-y-2 text-left text-sm text-slate-400">
              {[
                'Saved scan history with PDF reports',
                'Lessons, quizzes and progress tracking',
                'QR inspection before you open anything',
              ].map((item) => (
                <li key={item} className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-mint-400" aria-hidden="true" />
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="w-full max-w-md justify-self-center">
          <div className="mb-6 flex flex-col items-center text-center lg:items-start lg:text-left">
            <LogoMark size="lg" />
            <h1 className="mt-3 font-display text-2xl font-semibold tracking-tight text-strong">Welcome back</h1>
            <p className="mt-1 text-sm text-slate-400">Sign in to continue checking links and learning.</p>
          </div>

          <div className="glass-panel p-6">
            {location.state?.notice ? (
              <Alert tone="success" className="mb-4">
                {location.state.notice}
              </Alert>
            ) : null}
            {error ? (
              <Alert tone="danger" className="mb-4">
                {error}
              </Alert>
            ) : null}

            <GoogleAuthButton
              text="continue_with"
              onCredential={handleGoogle}
              loading={googleSubmitting}
              className="mb-3"
            />

            <div className="my-4 flex items-center gap-3">
              <span className="h-px flex-1 bg-line" aria-hidden="true" />
              <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">OR</span>
              <span className="h-px flex-1 bg-line" aria-hidden="true" />
            </div>

            <form onSubmit={submit} noValidate>
              <Field label="Email address" htmlFor="email">
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                />
              </Field>
              <Field label="Password" htmlFor="password">
                <div className="relative">
                  <Input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    className="pr-10"
                    placeholder="Your password"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((value) => !value)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-slate-500 transition-colors hover:text-strong"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </Field>

              <div className="mb-4 flex justify-end">
                <Link
                  to="/forgot-password"
                  className="text-sm font-medium text-accent-300 transition-colors hover:text-accent-200"
                >
                  Forgot your password?
                </Link>
              </div>

              <Button type="submit" className="w-full" loading={submitting}>
                Sign in
              </Button>
            </form>

            <p className="mt-5 text-center text-sm text-slate-400">
              New to LinkGuard?{' '}
              <Link
                to="/register"
                className="font-medium text-accent-300 transition-colors hover:text-accent-200"
              >
                Create a free account
              </Link>
            </p>
            <p className="mt-3 text-center text-xs leading-5 text-slate-500">
              By signing in you agree to the{' '}
              <Link to="/terms" className="underline underline-offset-2 hover:text-slate-300">
                Terms of Service
              </Link>{' '}
              and acknowledge the{' '}
              <Link to="/privacy" className="underline underline-offset-2 hover:text-slate-300">
                Privacy Policy
              </Link>
              .
            </p>
          </div>

          <p className="mt-5 flex items-start gap-2 text-xs leading-5 text-slate-500">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            Sessions use httpOnly cookies with CSRF protection. LinkGuard will never ask for your password outside
            this form.
          </p>
        </div>
      </div>
    </div>
  )
}
