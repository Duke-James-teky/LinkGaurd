import { useMemo, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Check, Eye, EyeOff, ShieldCheck, X } from 'lucide-react'
import clsx from 'clsx'
import { Alert, Button, Field, Input } from '../../components/ui'
import GoogleAuthButton from '../../components/GoogleAuthButton'
import { LogoMark } from '../../components/Logo'
import { useAuth } from '../../context/AuthContext'
import { useConfig } from '../../context/ConfigContext'

const RULES = [
  { key: 'length', label: (min) => `At least ${min} characters`, test: (value, min) => value.length >= min },
  { key: 'letter', label: () => 'Contains a letter', test: (value) => /[A-Za-z]/.test(value) },
  { key: 'number', label: () => 'Contains a number', test: (value) => /\d/.test(value) },
]

export default function Register() {
  const { register, loginWithGoogle, session, loading } = useAuth()
  const { config } = useConfig()
  const minLength = config?.password_min_length || 10
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', password: '', confirm: '' })
  const [accepted, setAccepted] = useState(false)
  const [marketing, setMarketing] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [googleSubmitting, setGoogleSubmitting] = useState(false)
  const [googleError, setGoogleError] = useState('')

  const checks = useMemo(
    () =>
      RULES.map((rule) => ({
        key: rule.key,
        label: rule.label(minLength),
        passed: rule.test(form.password, minLength),
      })),
    [form.password, minLength],
  )
  const passwordStrongEnough = checks.every((check) => check.passed)

  if (!loading && session) return <Navigate to="/app/dashboard" replace />

  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }))

  // Google creates the account with the same server-side consent record as the
  // form, so the required checkbox must be ticked first.
  const handleGoogle = async (credential) => {
    if (!accepted) {
      setGoogleError('Please agree to the Terms of Service and acknowledge the Privacy Policy to continue.')
      return
    }
    setError('')
    setGoogleError('')
    setGoogleSubmitting(true)
    try {
      await loginWithGoogle(credential, { accept_terms: true, marketing_opt_in: marketing })
      navigate('/app/dashboard', { replace: true })
    } catch (err) {
      setGoogleError(
        err.status === 0
          ? 'Google sign-up could not reach LinkGuard. Check your connection and try again.'
          : err.message || 'Google sign-up failed. Please try again.',
      )
    } finally {
      setGoogleSubmitting(false)
    }
  }

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!form.full_name.trim()) return setError('Enter your full name.')
    if (!passwordStrongEnough) return setError('Choose a password that meets every requirement below.')
    if (form.password !== form.confirm) return setError('The two passwords do not match.')
    if (!accepted) {
      return setError('Please agree to the Terms of Service and acknowledge the Privacy Policy to continue.')
    }

    setSubmitting(true)
    try {
      const data = await register({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
        accept_terms: true,
        marketing_opt_in: marketing,
      })
      if (data?.verification_token) {
        navigate(`/verify-email?token=${encodeURIComponent(data.verification_token)}`, { replace: true })
      } else {
        navigate('/app/dashboard', { replace: true })
      }
    } catch (err) {
      let message = err.message || 'Account creation failed.'
      if (err.details?.fields) {
        const first = Object.values(err.details.fields)[0]
        if (first) message = String(first)
      }
      setError(message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="container-page flex min-h-[calc(100vh-4rem)] items-center justify-center py-10 sm:py-16">
      <div className="w-full max-w-lg">
        <div className="mb-6 flex flex-col items-center text-center">
          <LogoMark size="lg" />
          <h1 className="mt-3 text-2xl font-semibold tracking-tight text-strong">Create your free account</h1>
          <p className="mt-1 text-sm text-slate-400">
            Save scans, track lessons and test yourself. No payment details required.
          </p>
        </div>

        <div className="surface p-6">
          {error ? <Alert tone="danger" className="mb-4">{error}</Alert> : null}
          {googleError ? <Alert tone="danger" className="mb-4">{googleError}</Alert> : null}

          <GoogleAuthButton
            text="signup_with"
            onCredential={handleGoogle}
            loading={googleSubmitting}
            disabled={!accepted}
            className={clsx(!accepted && 'mb-2')}
          />
          {!accepted ? (
            <p className="mb-2 text-center text-xs leading-5 text-slate-500">
              Tick the Terms and Privacy agreement below to continue with Google.
            </p>
          ) : null}

          <div className="my-4 flex items-center gap-3">
            <span className="h-px flex-1 bg-line" aria-hidden="true" />
            <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">OR</span>
            <span className="h-px flex-1 bg-line" aria-hidden="true" />
          </div>

          <form onSubmit={submit} noValidate>
            <Field label="Full name" htmlFor="full_name">
              <Input
                id="full_name"
                autoComplete="name"
                required
                minLength={2}
                maxLength={120}
                value={form.full_name}
                onChange={update('full_name')}
                placeholder="Your name"
              />
            </Field>
            <Field label="Email address" htmlFor="email">
              <Input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={form.email}
                onChange={update('email')}
                placeholder="you@example.com"
              />
            </Field>
            <Field label="Password" htmlFor="password">
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  minLength={minLength}
                  maxLength={128}
                  value={form.password}
                  onChange={update('password')}
                  className="pr-10"
                  placeholder="Create a password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-slate-500 hover:text-strong"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <ul className="mt-2 grid gap-1 sm:grid-cols-3">
                {checks.map((check) => (
                  <li
                    key={check.key}
                    className={`flex items-center gap-1 text-xs ${
                      check.passed ? 'text-emerald-300' : 'text-slate-500'
                    }`}
                  >
                    {check.passed ? (
                      <Check className="h-3 w-3" aria-hidden="true" />
                    ) : (
                      <X className="h-3 w-3" aria-hidden="true" />
                    )}
                    {check.label}
                  </li>
                ))}
              </ul>
            </Field>
            <Field label="Confirm password" htmlFor="confirm">
              <Input
                id="confirm"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                required
                value={form.confirm}
                onChange={update('confirm')}
                placeholder="Repeat your password"
                invalid={Boolean(form.confirm) && form.confirm !== form.password}
              />
            </Field>

            <div className="mb-3 space-y-3 rounded-xl border border-line bg-tint-weak p-3">
              <label className="flex items-start gap-2 text-sm leading-6 text-slate-300">
                <input
                  type="checkbox"
                  required
                  checked={accepted}
                  onChange={(event) => setAccepted(event.target.checked)}
                  className="mt-1 h-4 w-4 shrink-0 rounded border-edge text-accent-600 focus:ring-accent-400"
                />
                <span>
                  I agree to the{' '}
                  <Link to="/terms" className="font-medium text-accent-300 underline underline-offset-2 hover:text-accent-200">
                    Terms of Service
                  </Link>{' '}
                  and acknowledge that I have read the{' '}
                  <Link to="/privacy" className="font-medium text-accent-300 underline underline-offset-2 hover:text-accent-200">
                    Privacy Policy
                  </Link>
                  .
                </span>
              </label>
              <label className="flex items-start gap-2 text-sm leading-6 text-slate-400">
                <input
                  type="checkbox"
                  checked={marketing}
                  onChange={(event) => setMarketing(event.target.checked)}
                  className="mt-1 h-4 w-4 shrink-0 rounded border-edge text-accent-600 focus:ring-accent-400"
                />
                <span>Send me occasional security tips and product news. Optional.</span>
              </label>
            </div>

            <Button type="submit" className="w-full" loading={submitting}>
              Create account
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-400">
            Already have an account?{' '}
            <Link to="/signin" className="font-medium text-accent-300 hover:text-accent-200">
              Sign in
            </Link>
          </p>
        </div>

        <p className="mt-5 flex items-start justify-center gap-2 text-xs leading-5 text-slate-500">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          We store your email, name and the scans you choose to keep. You can delete your account at any time.
        </p>
      </div>
    </div>
  )
}
