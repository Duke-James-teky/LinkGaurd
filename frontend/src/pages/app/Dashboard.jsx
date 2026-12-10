import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowRight,
  Bookmark,
  BookmarkCheck,
  BookOpen,
  CheckCircle2,
  Crown,
  Flame,
  Globe,
  Link2,
  Play,
  Radar,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  Target,
} from 'lucide-react'
import { Area, AreaChart, ResponsiveContainer } from 'recharts'
import { api } from '../../lib/api'
import { riskTone, timeAgo } from '../../lib/format'
import { Button, Card, Input, LoadingBlock } from '../../components/ui'
import ShieldOrb from '../../components/ShieldOrb'
import { useAuth } from '../../context/AuthContext'

const METRIC_TONES = {
  mint: 'border-mint-400/30 bg-mint-500/10 text-mint-300',
  cyan: 'border-accent-400/30 bg-accent-400/10 text-accent-300',
  blue: 'border-signal-blue/40 bg-signal-blue/15 text-[#7dd3fc]',
  amber: 'border-amber-400/30 bg-amber-400/10 text-amber-700',
}

const QUICK_FEATURES = [
  { icon: ShieldCheck, label: 'Phishing check' },
  { icon: Radar, label: 'Redirect tracing' },
  { icon: Globe, label: 'Content signals' },
]

function MetricCard({ icon, value, label, hint, tone = 'cyan' }) {
  const Icon = icon

  return (
    <div className="surface relative overflow-hidden p-4 transition-colors duration-300 hover:border-accent-300 sm:p-5">
      <div className="pointer-events-none absolute -right-8 -top-10 h-24 w-24 rounded-full bg-accent-400/[0.06] blur-2xl" />
      <div className="relative flex items-center gap-3">
        <span
          className={`inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border ${
            METRIC_TONES[tone] || METRIC_TONES.cyan
          }`}
        >
          <Icon className="h-5 w-5" aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <p className="font-display text-xl font-semibold tracking-tight text-strong sm:text-2xl">{value}</p>
          <p className="truncate text-xs font-medium text-slate-400">{label}</p>
        </div>
      </div>
      {hint ? <p className="relative mt-3 truncate text-[11px] text-slate-500">{hint}</p> : null}
    </div>
  )
}

function SafetyRing({ score, empty = false }) {
  const radius = 51
  const circumference = 2 * Math.PI * radius
  const clamped = Math.min(Math.max(score, 0), 100)
  const offset = circumference - (clamped / 100) * circumference

  return (
    <div className="relative h-32 w-32 shrink-0">
      <svg viewBox="0 0 128 128" className="h-full w-full -rotate-90">
        <circle cx="64" cy="64" r={radius} fill="none" stroke="rgba(148, 163, 184, 0.16)" strokeWidth="10" />
        <circle
          cx="64"
          cy="64"
          r={radius}
          fill="none"
          stroke="url(#safety-ring-gradient)"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
        <defs>
          <linearGradient id="safety-ring-gradient" x1="20" y1="20" x2="108" y2="108" gradientUnits="userSpaceOnUse">
            <stop stopColor="#34f5c5" />
            <stop offset="0.55" stopColor="#22d3ee" />
            <stop offset="1" stopColor="#3b82f6" />
          </linearGradient>
        </defs>
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-2xl font-semibold text-strong">{empty ? '—' : `${clamped}%`}</span>
        <span className="mt-0.5 text-[10px] uppercase tracking-wide text-slate-500">Safety score</span>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const { user, subscription } = useAuth()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [quickUrl, setQuickUrl] = useState('')
  const [quickError, setQuickError] = useState('')

  const { data: stats, isLoading } = useQuery({
    queryKey: ['users', 'me', 'stats'],
    queryFn: () => api.get('/users/me/stats'),
  })

  const { data: scans } = useQuery({
    queryKey: ['scans', 'recent'],
    queryFn: () => api.get('/scans?page_size=6'),
  })

  const { data: tip } = useQuery({
    queryKey: ['education', 'tip', 'daily'],
    queryFn: () => api.get('/education/tips/daily'),
  })

  const tipState = useMutation({
    mutationFn: ({ id, payload }) => api.post(`/education/tips/${id}/state`, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['education', 'tip', 'daily'] }),
  })

  const quickScan = useMutation({
    mutationFn: (target) => api.post('/scans', { url: target }),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'stats'] })
      queryClient.invalidateQueries({ queryKey: ['scans', 'recent'] })
      if (data?.id) navigate(`/app/history/${data.id}`)
    },
    onError: (error) => setQuickError(error.message || 'The scan could not be completed.'),
  })

  const submitQuickScan = (event) => {
    event.preventDefault()
    const value = quickUrl.trim()
    if (!value) {
      setQuickError('Paste a link to scan first.')
      return
    }
    setQuickError('')
    quickScan.mutate(value)
  }

  const firstName = user?.full_name?.split(' ')[0] || 'there'
  const premium = Boolean(subscription?.is_premium)

  const scanStats = stats?.scans || {}
  const totalScans = scanStats.total_scans ?? 0
  const safeScans = scanStats.safe_scans ?? 0
  const safeShare = totalScans ? Math.round((safeScans / totalScans) * 100) : 0
  const averageRisk = Math.round(scanStats.average_risk_score ?? 0)
  const safetyScore = totalScans ? Math.max(100 - averageRisk, 0) : null
  const lessonsRead = stats?.learning?.articles_read ?? 0
  const quizzesCompleted = stats?.quizzes?.quizzes_completed ?? 0
  const quizAccuracy = Math.round(stats?.quizzes?.accuracy ?? 0)
  const questionsAnswered = stats?.quizzes?.questions_answered ?? 0
  const streak = stats?.learning?.streak_days ?? 0

  const recentScans = scans?.items || []
  const sparkData = [...recentScans].reverse().map((scan) => ({ risk: scan.risk_score ?? 0 }))

  return (
    <div className="space-y-4 sm:space-y-5">
      <section className="relative overflow-hidden rounded-3xl border border-edge bg-gradient-to-br from-[#0a1f45] via-ink-900 to-ink-950">
        <div className="pointer-events-none absolute inset-0 cyber-grid opacity-60" aria-hidden="true" />
        <div
          className="pointer-events-none absolute -left-24 top-1/2 h-72 w-72 -translate-y-1/2 rounded-full bg-signal-blue/25 blur-[110px]"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -right-12 -top-20 h-80 w-80 rounded-full bg-accent-400/20 blur-[120px]"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-signal-mint/10 to-transparent"
          aria-hidden="true"
        />

        <div className="relative flex flex-col gap-6 p-5 sm:p-7 lg:flex-row lg:items-center lg:gap-2">
          <div className="min-w-0 flex-1 animate-fade-up">
            <span className="inline-flex items-center gap-2 rounded-full border border-line bg-tint px-3 py-1 text-[11px] font-medium text-slate-300 backdrop-blur">
              <span className="status-dot" aria-hidden="true" />
              Workspace secured
            </span>

            <h1 className="mt-4 font-display text-4xl font-semibold tracking-tight text-strong sm:text-5xl">
              LinkGuard
            </h1>
            <p className="mt-1 bg-gradient-to-r from-accent-300 via-signal-mint to-emerald-300 bg-clip-text font-display text-2xl font-semibold tracking-tight text-transparent sm:text-3xl">
              Scan. Learn. Stay Safe.
            </p>
            <p className="mt-3 max-w-md text-sm leading-6 text-slate-400">
              Advanced cybersecurity for a safer online experience. Welcome back, {firstName} — check a link before you
              click it.
            </p>

            <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-mint-400/30 bg-mint-500/10 px-2.5 py-1 text-mint-300">
                <Flame className="h-3.5 w-3.5" aria-hidden="true" />
                {streak}-day streak
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-tint px-2.5 py-1 text-slate-300">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                {premium
                  ? 'Premium'
                  : subscription?.is_trial
                    ? `Trial · ${subscription?.days_remaining ?? 0} days left`
                    : 'Free plan'}
              </span>
            </div>

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Button as={Link} to="/app/scanner" size="lg">
                <ScanSearch className="h-4 w-4" aria-hidden="true" />
                Scan a Link
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
              <Button as={Link} to="/app/learn" variant="ghost" size="lg" className="text-slate-200">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-edge bg-tint">
                  <Play className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                Learn More
              </Button>
            </div>
          </div>

          <div className="pointer-events-none relative mx-auto hidden w-full max-w-[320px] shrink-0 lg:block">
            <ShieldOrb compact />
          </div>
        </div>
      </section>

      {isLoading ? (
        <LoadingBlock label="Loading your statistics…" rows={2} />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            icon={ShieldCheck}
            tone="mint"
            label="Links scanned"
            value={totalScans.toLocaleString()}
            hint={scanStats.last_scan_at ? `Last scan ${timeAgo(scanStats.last_scan_at)}` : 'No scans yet'}
          />
          <MetricCard
            icon={CheckCircle2}
            tone="cyan"
            label="Safe links"
            value={totalScans ? `${safeShare}%` : '—'}
            hint={totalScans ? `${safeScans} of ${totalScans} scans` : 'Nothing scanned yet'}
          />
          <MetricCard
            icon={BookOpen}
            tone="blue"
            label="Learning completed"
            value={lessonsRead.toLocaleString()}
            hint={`${quizzesCompleted} ${quizzesCompleted === 1 ? 'quiz' : 'quizzes'} completed`}
          />
          <MetricCard
            icon={Target}
            tone="amber"
            label="Quiz accuracy"
            value={`${quizAccuracy}%`}
            hint={`${questionsAnswered} questions answered`}
          />
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="font-display text-lg font-semibold text-strong">Quick Scan</h2>
          <p className="mt-1 text-sm text-slate-400">Check any URL for threats and get instant results.</p>

          <form onSubmit={submitQuickScan} className="mt-4">
            <div className="flex flex-col gap-2 sm:flex-row">
              <div className="relative flex-1">
                <Link2
                  className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                  aria-hidden="true"
                />
                <Input
                  id="quick-scan-url"
                  type="text"
                  inputMode="url"
                  autoComplete="off"
                  placeholder="https://example.com"
                  value={quickUrl}
                  onChange={(event) => setQuickUrl(event.target.value)}
                  maxLength={2048}
                  className="h-12 pl-10 text-base"
                  invalid={Boolean(quickError)}
                  disabled={quickScan.isPending}
                  aria-describedby={quickError ? 'quick-scan-error' : undefined}
                />
              </div>
              <Button type="submit" size="lg" className="shrink-0" loading={quickScan.isPending}>
                {quickScan.isPending ? 'Scanning…' : 'Scan Now'}
                {!quickScan.isPending ? <ArrowRight className="h-4 w-4" aria-hidden="true" /> : null}
              </Button>
            </div>
            {quickError ? (
              <p id="quick-scan-error" className="mt-2 flex items-start gap-1 text-xs text-red-300" role="alert">
                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                {quickError}
              </p>
            ) : null}
          </form>

          <div className="mt-4 flex flex-wrap gap-2">
            {QUICK_FEATURES.map((feature) => {
              const Icon = feature.icon
              return (
                <span
                  key={feature.label}
                  className="inline-flex items-center gap-1.5 rounded-full border border-line bg-tint px-3 py-1.5 text-[11px] font-medium text-slate-300"
                >
                  <Icon className="h-3.5 w-3.5 text-accent-300" aria-hidden="true" />
                  {feature.label}
                </span>
              )
            })}
          </div>
        </Card>

        <Card className="relative overflow-hidden bg-gradient-to-br from-amber-400/[0.07] via-ink-900 to-ink-950">
          <div className="pointer-events-none absolute -right-10 -top-12 h-44 w-44 rounded-full bg-amber-400/10 blur-3xl" />
          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center">
            <div className="min-w-0 flex-1">
              <h2 className="font-display text-lg font-semibold text-strong">Go Premium</h2>
              <p className="mt-2 text-sm leading-6 text-slate-400">
                Unlock deeper inspection and extended scan history. Compare the current plans, or ask the
                assistant what your access level includes.
              </p>
              <Button as={Link} to="/app/premium" variant="accent" size="sm" className="mt-4">
                {premium ? 'Manage plan' : 'Upgrade Now'}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
            <span className="hidden h-20 w-20 shrink-0 items-center justify-center rounded-2xl border border-amber-400/30 bg-gradient-to-br from-amber-400/25 via-amber-400/10 to-transparent text-amber-300 shadow-[0_0_28px_-12px_rgba(251,191,36,0.8)] sm:inline-flex">
              <Crown className="h-9 w-9" strokeWidth={1.5} aria-hidden="true" />
            </span>
          </div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-display text-sm font-semibold text-strong">Your Security Overview</h2>
            <span className="shrink-0 rounded-full border border-line bg-tint px-2 py-1 text-[11px] text-slate-400">
              {totalScans} {totalScans === 1 ? 'scan' : 'scans'}
            </span>
          </div>

          <div className="mt-4 flex items-center gap-4">
            <SafetyRing score={safetyScore ?? 0} empty={safetyScore === null} />
            <div className="min-w-0 flex-1">
              {sparkData.length > 1 ? (
                <ResponsiveContainer width="100%" height={90}>
                  <AreaChart data={sparkData} margin={{ top: 6, right: 2, bottom: 0, left: 2 }}>
                    <defs>
                      <linearGradient id="spark-fill" x1="0" y1="0" x2="0" y2="1">
                        <stop stopColor="#22d3ee" stopOpacity={0.45} />
                        <stop offset="1" stopColor="#22d3ee" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <Area
                      type="monotone"
                      dataKey="risk"
                      stroke="#22d3ee"
                      strokeWidth={2}
                      fill="url(#spark-fill)"
                      dot={{ r: 2.4, fill: '#67e8f9', strokeWidth: 0 }}
                      activeDot={false}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <p className="text-xs leading-5 text-slate-500">Run two scans to see how your risk score moves.</p>
              )}
              <p className="mt-1 text-[11px] uppercase tracking-wide text-slate-500">Risk score, recent scans</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-display text-sm font-semibold text-strong">Recent Scans</h2>
            <Link
              to="/app/history"
              className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-accent-300 transition-colors hover:text-strong"
            >
              View all
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>

          {recentScans.length ? (
            <ul className="mt-3 space-y-1">
              {recentScans.slice(0, 3).map((scan) => {
                const tone = riskTone(scan.risk_band)
                const Icon = tone.badge === 'danger' || tone.badge === 'warning' ? ShieldAlert : CheckCircle2
                return (
                  <li key={scan.id}>
                    <Link
                      to={`/app/history/${scan.id}`}
                      className="-mx-2 flex items-center gap-2.5 rounded-xl px-2 py-2 transition-colors hover:bg-tint"
                    >
                      <span
                        className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-line ${tone.bg} ${tone.text}`}
                      >
                        <Icon className="h-4 w-4" aria-hidden="true" />
                      </span>
                      <span className="min-w-0 flex-1 truncate text-sm text-slate-200">{scan.domain}</span>
                      <span className={`shrink-0 text-[11px] font-medium ${tone.text}`}>{tone.label}</span>
                      <span className="shrink-0 text-[11px] text-slate-500">{timeAgo(scan.created_at)}</span>
                    </Link>
                  </li>
                )
              })}
            </ul>
          ) : (
            <div className="mt-4">
              <p className="text-sm text-slate-500">No scans yet.</p>
              <Button as={Link} to="/app/scanner" size="sm" variant="secondary" className="mt-3">
                Run your first scan
              </Button>
            </div>
          )}
        </Card>

        <Card className="flex flex-col overflow-hidden">
          <div className="pointer-events-none absolute -right-12 -top-10 h-40 w-40 rounded-full bg-accent-400/10 blur-3xl" />
          <div className="relative flex items-center gap-3">
            <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-accent-400/30 bg-accent-400/10 text-accent-300">
              <BookOpen className="h-5 w-5" aria-hidden="true" />
            </span>
            <h2 className="font-display text-sm font-semibold text-strong">Cybersecurity Education</h2>
          </div>
          <p className="relative mt-3 text-sm leading-6 text-slate-400">
            Learn how to stay safe online with our easy-to-follow guides.
          </p>

          {tip ? (
            <div className="relative mt-3 rounded-xl border border-line bg-tint-weak p-3">
              <p className="text-xs leading-5 text-slate-300">{tip.text}</p>
              <div className="mt-2 flex items-center justify-between gap-2">
                <span className="truncate text-[10px] uppercase tracking-wide text-slate-500">{tip.category}</span>
                <button
                  type="button"
                  onClick={() => tipState.mutate({ id: tip.id, payload: { saved: !tip.saved } })}
                  className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-line px-2 py-1 text-[11px] font-medium text-signal-300 transition-colors hover:border-signal-300 hover:bg-signal-500/10"
                  aria-pressed={tip.saved}
                >
                  {tip.saved ? (
                    <>
                      <BookmarkCheck className="h-3.5 w-3.5" aria-hidden="true" /> Saved
                    </>
                  ) : (
                    <>
                      <Bookmark className="h-3.5 w-3.5" aria-hidden="true" /> Save
                    </>
                  )}
                </button>
              </div>
            </div>
          ) : null}

          <Button as={Link} to="/app/learn" size="sm" className="relative mt-4 w-full">
            Start Learning
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        </Card>
      </div>
    </div>
  )
}
