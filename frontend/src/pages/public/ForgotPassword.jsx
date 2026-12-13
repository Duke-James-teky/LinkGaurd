import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Mail } from 'lucide-react'
import { Alert, Button, Field, Input } from '../../components/ui'
import { api } from '../../lib/api'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const data = await api.post('/auth/forgot-password', { email: email.trim() })
      setStatus(data)
    } catch (err) {
      setError(err.message || 'The request could not be completed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="container-page flex min-h-[calc(100vh-4rem)] items-center justify-center py-10 sm:py-16">
      <div className="w-full max-w-md">
        <Link to="/signin" className="inline-flex items-center gap-1.5 text-sm text-slate-300 hover:text-slate-100">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to sign in
        </Link>

        <div className="surface mt-4 p-6">
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-accent-400/[0.08] text-accent-300">
            <Mail className="h-5 w-5" aria-hidden="true" />
          </span>
          <h1 className="mt-3 text-xl font-semibold text-slate-100">Reset your password</h1>
          <p className="mt-1 text-sm leading-6 text-slate-300">
            Enter the email address on your account. If it exists, we will send a reset link.
          </p>

          {error ? <Alert tone="danger" className="mt-4">{error}</Alert> : null}
          {status ? (
            <Alert tone="success" className="mt-4" title="Request received">
              <p>{status.message}</p>
              {status.reset_token ? (
                <p className="mt-2">
                  Email delivery is not configured on this development deployment, so use this link:{' '}
                  <Link
                    to={`/reset-password?token=${encodeURIComponent(status.reset_token)}`}
                    className="font-medium underline"
                  >
                    choose a new password
                  </Link>
                  .
                </p>
              ) : null}
            </Alert>
          ) : (
            <form onSubmit={submit} className="mt-4" noValidate>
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
              <Button type="submit" className="w-full" loading={submitting}>
                Send reset link
              </Button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
