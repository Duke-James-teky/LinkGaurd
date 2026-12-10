import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link2, ShieldCheck, Unlink } from 'lucide-react'
import { api } from '../lib/api'
import { Alert, Badge, Button, Card, Field, Input } from './ui'
import GoogleAuthButton from './GoogleAuthButton'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'

/** Connect or disconnect a Google sign-in identity for the signed-in account. */
export default function GoogleAccountCard() {
  const queryClient = useQueryClient()
  const toast = useToast()
  const { reload } = useAuth()
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['auth', 'google', 'status'],
    queryFn: () => api.get('/auth/google/status'),
  })

  const refresh = async (message) => {
    setPassword('')
    setError('')
    toast.success(message)
    await queryClient.invalidateQueries({ queryKey: ['auth', 'google', 'status'] })
    await reload()
  }

  const link = useMutation({
    mutationFn: ({ credential, password: value }) =>
      api.post('/auth/google/link', { credential, password: value }),
    onSuccess: () => refresh('Google sign-in is connected to your account.'),
    onError: (err) => setError(err.message || 'Google could not be connected. Please try again.'),
  })

  const unlink = useMutation({
    mutationFn: () => api.post('/auth/google/unlink', { password }),
    onSuccess: () => refresh('Google sign-in was disconnected. Use your password to sign in.'),
    onError: (err) => setError(err.message || 'Google could not be disconnected. Please try again.'),
  })

  if (isLoading) {
    return (
      <Card>
        <p className="text-sm text-slate-500">Checking Google sign-in…</p>
      </Card>
    )
  }

  // Nothing to manage when Google is not configured and no identity is linked.
  if (!data?.configured && !data?.linked) return null

  const linked = Boolean(data?.linked)
  const hasPassword = Boolean(data?.has_password)
  const busy = link.isPending || unlink.isPending

  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
          <Link2 className="h-4 w-4 text-accent-300" aria-hidden="true" />
          Google sign-in
        </h2>
        <Badge tone={linked ? 'success' : 'neutral'}>{linked ? 'Connected' : 'Not connected'}</Badge>
      </div>
      <p className="mt-2 text-sm leading-6 text-slate-400">
        Sign in with your Google account instead of typing your LinkGuard password. Google verifies your identity;
        LinkGuard still issues its own secure session.
      </p>

      {error ? (
        <Alert tone="danger" className="mt-3">
          {error}
        </Alert>
      ) : null}

      {linked ? (
        <div className="mt-3 space-y-3">
          <div className="rounded-xl border border-line bg-tint-weak px-3 py-2">
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-500">Connected account</p>
            <p className="mt-0.5 truncate text-sm text-slate-200">{data.email || 'Google account'}</p>
          </div>
          {hasPassword ? (
            <>
              <Field label="Confirm with your LinkGuard password" htmlFor="google-unlink-password">
                <Input
                  id="google-unlink-password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </Field>
              <Button
                variant="secondary"
                size="sm"
                loading={unlink.isPending}
                disabled={!password || busy}
                onClick={() => unlink.mutate()}
              >
                <Unlink className="h-4 w-4" aria-hidden="true" />
                Disconnect Google
              </Button>
              <p className="text-xs leading-5 text-slate-500">
                You can keep using your email and password after disconnecting.
              </p>
            </>
          ) : (
            <p className="flex items-start gap-2 text-xs leading-5 text-slate-500">
              <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Set a LinkGuard password above before disconnecting, so you can still sign in.
            </p>
          )}
        </div>
      ) : hasPassword ? (
        <div className="mt-3 space-y-3">
          <Field
            label="Confirm with your LinkGuard password"
            htmlFor="google-link-password"
            hint="Used only to confirm this change."
          >
            <Input
              id="google-link-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </Field>
          <GoogleAuthButton
            text="continue_with"
            loading={link.isPending}
            disabled={!password}
            onCredential={(credential) => {
              if (!password) {
                setError('Enter your LinkGuard password to confirm this change.')
                return
              }
              setError('')
              link.mutate({ credential, password })
            }}
          />
        </div>
      ) : (
        <p className="mt-3 text-xs leading-5 text-slate-500">
          Set a LinkGuard password above to manage Google sign-in for this account.
        </p>
      )}
    </Card>
  )
}
