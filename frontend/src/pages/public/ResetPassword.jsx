import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { KeyRound } from 'lucide-react'
import { Alert, Button, Field, Input } from '../../components/ui'
import { api } from '../../lib/api'
import { useConfig } from '../../context/ConfigContext'

export default function ResetPassword() {
  const { config } = useConfig()
  const minLength = config?.password_min_length || 10
  const [params] = useSearchParams()
  const token = params.get('token') || ''
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (password.length < minLength || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError(`Use at least ${minLength} characters, including a letter and a number.`)
      return
    }
    if (password !== confirm) {
      setError('The two passwords do not match.')
      return
    }
    setSubmitting(true)
    try {
      const data = await api.post('/auth/reset-password', { token, password })
      setMessage(data.message)
    } catch (err) {
      setError(err.message || 'The password could not be reset.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="container-page flex min-h-[calc(100vh-4rem)] items-center justify-center py-10 sm:py-16">
      <div className="w-full max-w-md">
        <div className="surface p-6">
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-accent-400/[0.08] text-accent-300">
            <KeyRound className="h-5 w-5" aria-hidden="true" />
          </span>
          <h1 className="mt-3 text-xl font-semibold text-slate-100">Choose a new password</h1>

          {!token ? (
            <Alert tone="warning" className="mt-4" title="This link is incomplete">
              Open the reset link from your email again, or{' '}
              <Link to="/forgot-password" className="font-medium underline">
                request a new one
              </Link>
              .
            </Alert>
          ) : message ? (
            <Alert tone="success" className="mt-4" title="Password updated">
              <p>{message}</p>
              <Link to="/signin" className="mt-2 inline-block font-medium underline">
                Continue to sign in
              </Link>
            </Alert>
          ) : (
            <form onSubmit={submit} className="mt-4" noValidate>
              {error ? <Alert tone="danger" className="mb-4">{error}</Alert> : null}
              <Field
                label="New password"
                htmlFor="password"
                hint={`At least ${minLength} characters, including a letter and a number.`}
              >
                <Input
                  id="password"
                  type="password"
                  autoComplete="new-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </Field>
              <Field label="Confirm new password" htmlFor="confirm">
                <Input
                  id="confirm"
                  type="password"
                  autoComplete="new-password"
                  required
                  value={confirm}
                  onChange={(event) => setConfirm(event.target.value)}
                  invalid={Boolean(confirm) && confirm !== password}
                />
              </Field>
              <Button type="submit" className="w-full" loading={submitting}>
                Update password
              </Button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
