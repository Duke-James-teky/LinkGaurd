import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, CheckCircle2, Mail, MessageSquare, Phone, RotateCcw, ShieldCheck, User } from 'lucide-react'
import { api } from '../../lib/api'
import { formatDate } from '../../lib/format'
import {
  Alert,
  Badge,
  Button,
  Card,
  Field,
  Input,
  LoadingBlock,
  Modal,
  SectionHeading,
  Tabs,
  Textarea,
} from '../../components/ui'
import { useAuth } from '../../context/AuthContext'
import { useConfig } from '../../context/ConfigContext'
import { useToast } from '../../context/ToastContext'

const PREFERENCE_FIELDS = [
  { key: 'account_security', label: 'Account security', hint: 'Sign-in alerts and security changes.' },
  { key: 'feedback_updates', label: 'Support replies', hint: 'Updates on feedback and support tickets.' },
  { key: 'education_updates', label: 'Learning reminders', hint: 'New lessons and progress nudges.' },
  { key: 'threat_updates', label: 'Threat advisories', hint: 'New Threat Watch entries.' },
  { key: 'product_announcements', label: 'Product announcements', hint: 'Feature launches and Premium updates.' },
  { key: 'system_notifications', label: 'System notifications', hint: 'Essential service messages.' },
]

export default function Profile() {
  const { user, subscription, updateOnboarding, reload, setSession } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState('profile')
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [verificationLink, setVerificationLink] = useState('')

  const { data: profile, isLoading } = useQuery({
    queryKey: ['users', 'me', 'profile'],
    queryFn: () => api.get('/users/me'),
  })

  const [form, setForm] = useState({
    full_name: '',
    country: '',
    headline: '',
    bio: '',
    security_goal: '',
    timezone: '',
  })

  useEffect(() => {
    if (profile) {
      setForm({
        full_name: profile.full_name || '',
        country: profile.profile?.country || '',
        headline: profile.profile?.headline || '',
        bio: profile.profile?.bio || '',
        security_goal: profile.profile?.security_goal || '',
        timezone: profile.profile?.timezone || '',
      })
    }
  }, [profile])

  const saveProfile = useMutation({
    mutationFn: (payload) => api.patch('/users/me', payload),
    onSuccess: async () => {
      toast.success('Profile updated.')
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'profile'] })
      await reload()
    },
    onError: (err) => toast.error(err.message || 'The profile could not be saved.'),
  })

  const resendVerification = useMutation({
    mutationFn: () => api.post('/auth/resend-verification'),
    onSuccess: (data) => {
      toast.success(data.message)
      if (data.verification_token) {
        setVerificationLink(`/verify-email?token=${encodeURIComponent(data.verification_token)}`)
      }
    },
    onError: (err) => toast.error(err.message || 'The verification email could not be sent.'),
  })

  const restartTour = useMutation({
    mutationFn: () => api.post('/users/me/onboarding/restart'),
    onSuccess: (data) => {
      updateOnboarding(data)
      toast.info('The guided tour will open on your dashboard.')
      navigate('/app/dashboard')
    },
    onError: (err) => toast.error(err.message || 'The tour could not be restarted.'),
  })

  const changePassword = useMutation({
    mutationFn: (payload) => api.post('/auth/change-password', payload),
    onSuccess: (data) => {
      setSession(null)
      queryClient.clear()
      navigate('/signin', { state: { notice: data.message } })
    },
    onError: (err) => toast.error(err.message || 'The password could not be changed.'),
  })

  const deleteAccount = useMutation({
    mutationFn: (payload) => api.delete('/users/me', { body: payload }),
    onSuccess: () => {
      setSession(null)
      queryClient.clear()
      navigate('/', { replace: true })
    },
    onError: (err) => toast.error(err.message || 'The account could not be deleted.'),
  })

  const submitProfile = (event) => {
    event.preventDefault()
    saveProfile.mutate({
      full_name: form.full_name.trim(),
      country: form.country.trim() || null,
      headline: form.headline.trim() || null,
      bio: form.bio.trim() || null,
      security_goal: form.security_goal.trim() || null,
      timezone: form.timezone.trim() || null,
    })
  }

  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }))

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Profile"
        title="Account and preferences"
        description="Manage your details, password, notifications and privacy."
      />

      <Tabs
        items={[
          { value: 'profile', label: 'Profile' },
          { value: 'security', label: 'Security' },
          { value: 'notifications', label: 'Notifications' },
          { value: 'privacy', label: 'Privacy & data' },
        ]}
        value={tab}
        onChange={setTab}
        className="max-w-full"
      />

      {tab === 'profile' ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
              <User className="h-4 w-4 text-accent-700" aria-hidden="true" />
              Your details
            </h2>
            {isLoading ? (
              <LoadingBlock label="Loading profile…" rows={4} className="mt-3" />
            ) : (
              <form onSubmit={submitProfile} className="mt-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field label="Full name" htmlFor="profile-name" required>
                    <Input id="profile-name" value={form.full_name} onChange={update('full_name')} required minLength={2} />
                  </Field>
                  <Field label="Email address" htmlFor="profile-email" hint="Email changes are not self-service yet.">
                    <Input id="profile-email" value={profile?.email || user?.email || ''} disabled />
                  </Field>
                  <Field label="Country" htmlFor="profile-country">
                    <Input id="profile-country" value={form.country} onChange={update('country')} maxLength={80} />
                  </Field>
                  <Field label="Time zone" htmlFor="profile-timezone" hint="For example: Africa/Lagos">
                    <Input id="profile-timezone" value={form.timezone} onChange={update('timezone')} maxLength={64} />
                  </Field>
                </div>
                <Field label="Headline" htmlFor="profile-headline" hint="Optional — a short line about your security goals.">
                  <Input id="profile-headline" value={form.headline} onChange={update('headline')} maxLength={120} />
                </Field>
                <Field label="Security goal" htmlFor="profile-goal">
                  <Input
                    id="profile-goal"
                    value={form.security_goal}
                    onChange={update('security_goal')}
                    maxLength={200}
                    placeholder="For example: stop falling for delivery scams"
                  />
                </Field>
                <Field label="About you" htmlFor="profile-bio">
                  <Textarea id="profile-bio" value={form.bio} onChange={update('bio')} maxLength={1000} rows={3} />
                </Field>
                <Button type="submit" loading={saveProfile.isPending}>Save profile</Button>
              </form>
            )}
          </Card>

          <div className="space-y-4">
            <Card>
              <h2 className="text-sm font-semibold text-slate-800">Account status</h2>
              <dl className="mt-2 space-y-2 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Role</dt>
                  <dd><Badge tone={user?.role === 'admin' ? 'warning' : 'neutral'}>{user?.role}</Badge></dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Email</dt>
                  <dd>
                    {profile?.is_email_verified || user?.is_email_verified ? (
                      <Badge tone="success" icon={CheckCircle2}>Verified</Badge>
                    ) : (
                      <Badge tone="warning">Unverified</Badge>
                    )}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Member since</dt>
                  <dd className="text-slate-800">{formatDate(profile?.created_at || user?.created_at)}</dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">Plan</dt>
                  <dd><Badge tone={subscription?.is_premium ? 'accent' : 'neutral'}>{subscription?.plan || 'free'}</Badge></dd>
                </div>
              </dl>
              {!(profile?.is_email_verified || user?.is_email_verified) ? (
                <div className="mt-3 border-t border-line pt-3">
                  <p className="text-xs text-slate-600">Verify your email to secure account recovery.</p>
                  <Button
                    variant="secondary"
                    size="sm"
                    className="mt-2"
                    loading={resendVerification.isPending}
                    onClick={() => resendVerification.mutate()}
                  >
                    <Mail className="h-4 w-4" aria-hidden="true" />
                    Resend verification
                  </Button>
                  {verificationLink ? (
                    <a href={verificationLink} className="mt-2 block text-xs font-medium text-accent-700 underline">
                      Open your verification link
                    </a>
                  ) : null}
                </div>
              ) : null}
            </Card>

            <PhoneSecurityCard profile={profile} />

            <Card>
              <h2 className="text-sm font-semibold text-slate-800">Guided tour</h2>
              <p className="mt-1 text-xs leading-5 text-slate-600">
                Replay the six-step introduction to the dashboard, scanners, learning and support.
              </p>
              <Button
                variant="secondary"
                size="sm"
                className="mt-3"
                loading={restartTour.isPending}
                onClick={() => restartTour.mutate()}
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                Restart tour
              </Button>
            </Card>
          </div>
        </div>
      ) : null}

      {tab === 'security' ? (
        <SecurityTab
          onSubmit={(payload) => changePassword.mutate(payload)}
          loading={changePassword.isPending}
          lastLogin={profile?.last_login_at || user?.last_login_at}
        />
      ) : null}

      {tab === 'notifications' ? <NotificationPreferencesTab /> : null}

      {tab === 'privacy' ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
              <ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />
              Your data
            </h2>
            <div className="mt-2 space-y-2 text-sm leading-6 text-slate-600">
              <p>LinkGuard stores your name, email, profile details and the scans you choose to save.</p>
              <p>Anonymous scans made on the public site are not stored and cannot be linked to you.</p>
              <p>Deleting a scan removes its report immediately. Deleting your account removes your profile, scans and learning records.</p>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button as="a" href="/app/history" variant="secondary" size="sm">Manage scan history</Button>
              <Button as="a" href="/app/profile/support" variant="secondary" size="sm">Contact support</Button>
            </div>
          </Card>

          <Card className="border-danger">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-red-700">
              <AlertTriangle className="h-4 w-4" aria-hidden="true" />
              Danger zone
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Deleting your account is permanent. Saved scans, quiz attempts and learning progress are removed. Active
              payment records may be retained where required for accounting.
            </p>
            <Button variant="danger" size="sm" className="mt-3" onClick={() => setDeleteOpen(true)}>
              Delete my account
            </Button>
          </Card>
        </div>
      ) : null}

      <DeleteAccountModal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        loading={deleteAccount.isPending}
        onSubmit={(payload) => deleteAccount.mutate(payload)}
      />
    </div>
  )
}

function PhoneSecurityCard({ profile }) {
  const toast = useToast()
  const queryClient = useQueryClient()
  const phoneProfile = profile?.profile || {}
  const verified = Boolean(phoneProfile.phone_number && phoneProfile.phone_verified_at)
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)
  const [changing, setChanging] = useState(false)
  const [smsAlerts, setSmsAlerts] = useState(Boolean(phoneProfile.sms_security_alerts))

  useEffect(() => {
    setSmsAlerts(Boolean(phoneProfile.sms_security_alerts))
  }, [phoneProfile.sms_security_alerts])

  const requestCode = useMutation({
    mutationFn: () => api.post('/users/me/phone-verification', { phone_number: phone.trim() }),
    onSuccess: (result) => {
      setCodeSent(true)
      setCode('')
      toast.success(result.message || 'Verification code sent.')
    },
    onError: (err) => toast.error(err.message || 'The verification SMS could not be sent.'),
  })

  const confirmCode = useMutation({
    mutationFn: () => api.post('/users/me/phone-verification/confirm', { code: code.trim() }),
    onSuccess: async (result) => {
      setCodeSent(false)
      setChanging(false)
      setPhone('')
      setCode('')
      setSmsAlerts(false)
      await queryClient.invalidateQueries({ queryKey: ['users', 'me', 'profile'] })
      toast.success(result.message || 'Phone number verified.')
    },
    onError: (err) => toast.error(err.message || 'The verification code could not be confirmed.'),
  })

  const saveAlerts = useMutation({
    mutationFn: (enabled) => api.patch('/users/me', { sms_security_alerts: enabled }),
    onSuccess: async (updated) => {
      setSmsAlerts(Boolean(updated.profile?.sms_security_alerts))
      await queryClient.invalidateQueries({ queryKey: ['users', 'me', 'profile'] })
      toast.success('SMS security-alert preference saved.')
    },
    onError: (err) => toast.error(err.message || 'SMS preference could not be saved.'),
  })

  const canShowVerifiedNumber = verified && !changing

  return (
    <Card>
      <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
        <Phone className="h-4 w-4 text-accent-700" aria-hidden="true" />
        Phone and SMS security
      </h2>
      <p className="mt-1 text-xs leading-5 text-slate-500">
        Verify your number to receive optional account-security alerts by SMS. LinkGuard uses Brevo for transactional SMS.
      </p>

      {canShowVerifiedNumber ? (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-sm font-medium text-slate-800">{phoneProfile.phone_number}</p>
            <Badge tone="success" icon={CheckCircle2}>Phone verified</Badge>
          </div>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => {
              setChanging(true)
              setCodeSent(false)
              setCode('')
            }}
          >
            Change number
          </Button>
        </div>
      ) : (
        <div className="mt-3 space-y-3">
          <form
            onSubmit={(event) => {
              event.preventDefault()
              requestCode.mutate()
            }}
            className="space-y-2"
          >
            <Field
              label="Phone number"
              htmlFor="profile-phone-number"
              hint="Enter the full international number, including + and country code. Example: +2348012345678."
            >
              <Input
                id="profile-phone-number"
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                placeholder="+2348012345678"
                pattern="\\+[1-9][0-9]{7,14}"
                maxLength={16}
                required
              />
            </Field>
            <div className="flex flex-wrap gap-2">
              <Button type="submit" size="sm" loading={requestCode.isPending} disabled={phone.trim().length < 9}>
                <MessageSquare className="h-4 w-4" aria-hidden="true" />
                Send verification code
              </Button>
              {changing ? (
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setChanging(false)
                    setPhone('')
                    setCodeSent(false)
                  }}
                >
                  Cancel
                </Button>
              ) : null}
            </div>
          </form>

          {codeSent ? (
            <form
              onSubmit={(event) => {
                event.preventDefault()
                confirmCode.mutate()
              }}
              className="rounded-lg border border-line p-3"
            >
              <Field label="Six-digit verification code" htmlFor="profile-phone-code" hint="The code expires in 10 minutes.">
                <Input
                  id="profile-phone-code"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  value={code}
                  onChange={(event) => setCode(event.target.value.replace(/[^0-9]/g, '').slice(0, 6))}
                  maxLength={6}
                  pattern="[0-9]{6}"
                  placeholder="000000"
                  required
                />
              </Field>
              <Button type="submit" size="sm" loading={confirmCode.isPending} disabled={code.length !== 6}>
                Confirm phone number
              </Button>
            </form>
          ) : null}
        </div>
      )}

      {verified && !changing ? (
        <div className="mt-4 border-t border-line pt-3">
          <label className="flex items-start gap-3 text-sm">
            <input
              type="checkbox"
              checked={smsAlerts}
              onChange={(event) => setSmsAlerts(event.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-accent-600 focus:ring-accent-500"
            />
            <span>
              <span className="flex items-center gap-2 font-medium text-slate-800">
                Receive SMS security alerts
              </span>
              <span className="mt-0.5 block text-xs leading-5 text-slate-500">
                Allow transactional SMS when your password is changed or reset. This is optional and can be switched off at any time.
              </span>
            </span>
          </label>
          <Button
            size="sm"
            variant="secondary"
            className="mt-3"
            loading={saveAlerts.isPending}
            disabled={smsAlerts === Boolean(phoneProfile.sms_security_alerts)}
            onClick={() => saveAlerts.mutate(smsAlerts)}
          >
            Save SMS preference
          </Button>
        </div>
      ) : null}
    </Card>
  )
}

function SecurityTab({ onSubmit, loading, lastLogin }) {
  const { config } = useConfig()
  const minLength = config?.password_min_length || 10
  const [form, setForm] = useState({ current_password: '', new_password: '', confirm: '' })
  const [error, setError] = useState('')

  const submit = (event) => {
    event.preventDefault()
    setError('')
    if (form.new_password.length < minLength || !/[A-Za-z]/.test(form.new_password) || !/\d/.test(form.new_password)) {
      setError(`Use at least ${minLength} characters, including a letter and a number.`)
      return
    }
    if (form.new_password !== form.confirm) {
      setError('The new passwords do not match.')
      return
    }
    onSubmit({ current_password: form.current_password, new_password: form.new_password })
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card>
        <h2 className="text-sm font-semibold text-slate-800">Change password</h2>
        <p className="mt-1 text-xs text-slate-500">
          Changing your password signs you out of all sessions.
        </p>
        <form onSubmit={submit} className="mt-3">
          {error ? <Alert tone="danger" className="mb-3">{error}</Alert> : null}
          <Field label="Current password" htmlFor="current-password">
            <Input
              id="current-password"
              type="password"
              autoComplete="current-password"
              required
              value={form.current_password}
              onChange={(event) => setForm((c) => ({ ...c, current_password: event.target.value }))}
            />
          </Field>
          <Field
            label="New password"
            htmlFor="new-password"
            hint={`At least ${minLength} characters, a letter and a number.`}
          >
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              required
              value={form.new_password}
              onChange={(event) => setForm((c) => ({ ...c, new_password: event.target.value }))}
            />
          </Field>
          <Field label="Confirm new password" htmlFor="confirm-password">
            <Input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              required
              value={form.confirm}
              onChange={(event) => setForm((c) => ({ ...c, confirm: event.target.value }))}
            />
          </Field>
          <Button type="submit" loading={loading}>Update password</Button>
        </form>
      </Card>

      <Card>
        <h2 className="text-sm font-semibold text-slate-800">Session security</h2>
        <ul className="mt-2 space-y-2 text-sm leading-6 text-slate-600">
          <li>Session cookies are httpOnly and same-site; the CSRF token is required for state-changing requests.</li>
          <li>Passwords are stored as Argon2id hashes, never in plain text.</li>
          <li>Last recorded sign-in: {lastLogin ? formatDate(lastLogin, { hour: '2-digit', minute: '2-digit' }) : 'not available'}.</li>
          <li>Sign out from the sidebar or account menu when using a shared device.</li>
        </ul>
      </Card>
    </div>
  )
}

function NotificationPreferencesTab() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['users', 'me', 'notification-preferences'],
    queryFn: () => api.get('/users/me/notification-preferences'),
  })
  const [values, setValues] = useState(null)

  useEffect(() => {
    if (data) setValues(data)
  }, [data])

  const save = useMutation({
    mutationFn: (payload) => api.patch('/users/me/notification-preferences', payload),
    onSuccess: (updated) => {
      setValues(updated)
      toast.success('Notification preferences saved.')
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'notification-preferences'] })
    },
    onError: (err) => toast.error(err.message || 'Preferences could not be saved.'),
  })

  if (isLoading || !values) return <LoadingBlock label="Loading preferences…" rows={4} />

  return (
    <Card>
      <h2 className="text-sm font-semibold text-slate-800">Email and in-app notifications</h2>
      <p className="mt-1 text-xs text-slate-500">
        Security alerts about your account should stay enabled. Other categories are optional.
      </p>
      <ul className="mt-4 divide-y divide-white/[0.07]">
        {PREFERENCE_FIELDS.map((field) => (
          <li key={field.key} className="flex items-start justify-between gap-4 py-3">
            <div>
              <p className="text-sm font-medium text-slate-800">{field.label}</p>
              <p className="text-xs text-slate-500">{field.hint}</p>
            </div>
            <label className="relative inline-flex shrink-0 cursor-pointer items-center">
              <input
                type="checkbox"
                className="peer sr-only"
                checked={Boolean(values[field.key])}
                onChange={(event) => setValues((current) => ({ ...current, [field.key]: event.target.checked }))}
              />
              <span className="h-6 w-11 rounded-full bg-slate-300 transition peer-checked:bg-accent-500 peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-accent-600" />
              <span className="absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white transition peer-checked:translate-x-5" />
              <span className="sr-only">{field.label}</span>
            </label>
          </li>
        ))}
      </ul>
      <Button className="mt-4" loading={save.isPending} onClick={() => save.mutate(values)}>
        Save preferences
      </Button>
    </Card>
  )
}

function DeleteAccountModal({ open, onClose, loading, onSubmit }) {
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')

  useEffect(() => {
    if (!open) {
      setPassword('')
      setConfirm('')
    }
  }, [open])

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Delete your account"
      description="This action is permanent."
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={loading}>Cancel</Button>
          <Button
            variant="danger"
            loading={loading}
            disabled={!password || confirm.trim().toUpperCase() !== 'DELETE'}
            onClick={() => onSubmit({ password, confirm })}
          >
            Delete account
          </Button>
        </>
      }
    >
      <Alert tone="danger" className="mb-4" title="This cannot be undone">
        Your profile, saved scans, quiz attempts and learning progress will be deleted.
      </Alert>
      <Field label="Current password" htmlFor="delete-password">
        <Input
          id="delete-password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
      </Field>
      <Field label='Type "DELETE" to confirm' htmlFor="delete-confirm">
        <Input
          id="delete-confirm"
          value={confirm}
          onChange={(event) => setConfirm(event.target.value)}
          placeholder="DELETE"
        />
      </Field>
    </Modal>
  )
}
