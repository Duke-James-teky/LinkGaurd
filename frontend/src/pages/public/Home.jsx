import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Globe2,
  GraduationCap,
  Link2,
  ListChecks,
  QrCode,
  Radar,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { api } from '../../lib/api'
import { formatDate, SEVERITY_TONES } from '../../lib/format'
import { Alert, Badge, Button, Card, Input } from '../../components/ui'
import ScanResult from '../../components/ScanResult'
import ShieldOrb from '../../components/ShieldOrb'
import { useAuth } from '../../context/AuthContext'
import { useConfig, whatsappLink } from '../../context/ConfigContext'

const FEATURES = [
  {
    icon: Link2,
    title: 'Link analysis',
    body: 'Syntax checks, punycode detection, suspicious hosts and obfuscated destinations are inspected before you click.',
  },
  {
    icon: Globe2,
    title: 'Domain intelligence',
    body: 'Registration age, registrar and DNS records from RDAP and DNS help reveal newly created or abandoned domains.',
  },
  {
    icon: ScanSearch,
    title: 'Redirect tracing',
    body: 'Every redirect hop is re-validated so a friendly-looking short link cannot quietly lead somewhere dangerous.',
  },
  {
    icon: QrCode,
    title: 'QR inspection',
    body: 'Upload or scan a QR code, see the destination first, and decide for yourself whether to continue.',
  },
  {
    icon: GraduationCap,
    title: 'Practical learning',
    body: 'Short lessons on phishing, social engineering, passwords and safe browsing, with progress and streaks.',
  },
  {
    icon: ListChecks,
    title: 'Knowledge checks',
    body: 'Quizzes built from a reviewed question bank, with explanations after every answer.',
  },
]

const STEPS = [
  {
    number: '01',
    title: 'Paste or upload',
    body: 'Submit a link or QR code. LinkGuard validates it first and blocks private, loopback and metadata addresses.',
  },
  {
    number: '02',
    title: 'We inspect the signals',
    body: 'Domain records, redirects, page content, brand impersonation, typosquatting and optional threat feeds are combined.',
  },
  {
    number: '03',
    title: 'You get a clear result',
    body: 'A 0–100 risk score, a plain-language verdict, the specific findings behind it, and what to do next.',
  },
]

const FAQS = [
  {
    q: 'Does a low risk score mean a site is safe?',
    a: 'No. A scan reports automated indicators at a point in time. A site can change, be compromised later, or use techniques our checks cannot see. Treat the score as one input, never as a guarantee.',
  },
  {
    q: 'Does LinkGuard open the link for me?',
    a: 'No. LinkGuard inspects the destination from the server and never opens it in your browser. Redirect hops are followed with validation, not by sending you there.',
  },
  {
    q: 'Are anonymous scans saved?',
    a: 'No. Scans made from this page are not stored and are not linked to an account. Sign in to keep a private history you can revisit or delete.',
  },
  {
    q: 'What does Premium cost?',
    a: 'Premium plans and prices are published inside the Premium page, but checkout is closed until launch. When it opens, payment will use Paystack hosted checkout and Premium will activate only after the server verifies the transaction. Every new account gets a full-access trial first.',
  },
  {
    q: 'How do I report a wrong result?',
    a: 'Use the feedback form on a saved scan, or the Support page after signing in. Reports go to the review inbox and help improve the checks.',
  },
]

const HERO_PROOF = [
  ['Verdict in plain language', 'Dangerous, suspicious, likely safe or unable to determine.'],
  ['The evidence behind it', 'Each finding includes severity, description and a recommendation.'],
  ['Domain and redirect context', 'Registration age, DNS records and every hop that was followed.'],
  ['A report you can keep', 'Saved scans can be downloaded as a PDF for your records.'],
]

export default function Home() {
  const [url, setUrl] = useState('')
  const [result, setResult] = useState(null)
  const { session } = useAuth()
  const { config } = useConfig()

  const scan = useMutation({
    mutationFn: (target) => api.post('/public/scan', { url: target }),
    onSuccess: (data) => setResult(data),
  })

  const { data: articles } = useQuery({
    queryKey: ['public', 'articles', 'home'],
    queryFn: () => api.get('/public/education/articles?page_size=3'),
  })

  const { data: threats } = useQuery({
    queryKey: ['public', 'threats', 'home'],
    queryFn: () => api.get('/public/threats?page_size=3'),
  })

  const submit = (event) => {
    event.preventDefault()
    if (!url.trim()) return
    setResult(null)
    scan.mutate(url.trim())
  }

  const supportHref = whatsappLink(config, 'Hello LinkGuard, I would like to learn more about the platform.')

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0 cyber-grid" aria-hidden="true" />
        <div
          className="pointer-events-none absolute -left-40 top-0 h-96 w-96 rounded-full bg-signal-blue/20 blur-[120px]"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -right-24 top-16 h-[28rem] w-[28rem] rounded-full bg-accent-400/10 blur-[130px]"
          aria-hidden="true"
        />

        <div className="container-page relative grid gap-12 py-14 sm:py-20 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:gap-10 lg:py-24">
          <div className="animate-fade-up">
            <Badge
              tone="accent"
              icon={ShieldCheck}
              className="border-accent-400/30 bg-accent-400/10 text-accent-200"
            >
              Practical link safety, before you click
            </Badge>
            <h1 className="mt-5 font-display text-[2rem] font-semibold leading-[1.1] tracking-tight text-strong sm:text-5xl lg:text-[3.35rem]">
              Check Before You Click.{' '}
              <span className="text-gradient-cyan">Stay Ahead of Online Threats.</span>
            </h1>
            <p className="mt-4 max-w-xl text-base leading-7 text-slate-400 sm:text-lg">
              Scan suspicious links, understand potential threats, and build safer online habits with LinkGuard.
            </p>

            <form onSubmit={submit} className="mt-8 max-w-xl">
              <label htmlFor="hero-url" className="mb-2 block text-sm font-medium text-slate-300">
                Paste a link to inspect
              </label>
              <div className="flex flex-col gap-2 sm:flex-row">
                <div className="relative flex-1">
                  <Link2
                    className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                    aria-hidden="true"
                  />
                  <Input
                    id="hero-url"
                    type="text"
                    inputMode="url"
                    autoComplete="off"
                    placeholder="https://example.com/verify-account"
                    value={url}
                    onChange={(event) => setUrl(event.target.value)}
                    className="h-12 pl-10 text-base shadow-glow-sm"
                    maxLength={2048}
                  />
                </div>
                <Button type="submit" variant="accent" size="lg" loading={scan.isPending} className="shrink-0">
                  {scan.isPending ? 'Scanning…' : 'Scan link'}
                  {!scan.isPending ? <ArrowRight className="h-4 w-4" aria-hidden="true" /> : null}
                </Button>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                Anonymous scans are not saved. LinkGuard never opens the link in your browser.
              </p>
            </form>

            {scan.isError ? (
              <Alert tone="danger" className="mt-4 max-w-xl">
                {scan.error?.message || 'The link could not be scanned.'}
              </Alert>
            ) : null}

            <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-mint-400" aria-hidden="true" />
                No account needed to try
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-mint-400" aria-hidden="true" />
                Sandboxed scanning
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-mint-400" aria-hidden="true" />
                Explanations, not just a score
              </span>
            </div>
          </div>

          <div className="relative">
            <div className="relative mx-auto max-w-md">
              <ShieldOrb />
              <div className="pointer-events-none absolute inset-0 hidden sm:block" aria-hidden="true">
                <span className="absolute left-0 top-[18%] rounded-full border border-line bg-ink-900/80 px-3 py-1.5 text-[11px] font-medium text-signal-200 shadow-card backdrop-blur">
                  0–100 risk score
                </span>
                <span className="absolute bottom-[22%] right-0 rounded-full border border-line bg-ink-900/80 px-3 py-1.5 text-[11px] font-medium text-mint-300 shadow-card backdrop-blur">
                  Every hop validated
                </span>
              </div>
            </div>

            <div className="glass-panel mt-4 p-4 sm:p-5">
              <div className="flex items-center justify-between gap-3 border-b border-line pb-3">
                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-signal-300">
                  What you get
                </p>
                <span className="inline-flex items-center gap-1 rounded-full border border-mint-400/25 bg-mint-500/10 px-2 py-0.5 text-[10px] font-medium text-mint-300">
                  <span className="status-dot" aria-hidden="true" />
                  Live checks
                </span>
              </div>
              <ul className="mt-4 grid gap-3 sm:grid-cols-2">
                {HERO_PROOF.map(([title, body]) => (
                  <li key={title} className="flex gap-2.5">
                    <span className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-signal-500/20 bg-signal-500/10 text-signal-300">
                      <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                    </span>
                    <span>
                      <span className="block text-xs font-semibold text-strong">{title}</span>
                      <span className="mt-0.5 block text-[11px] leading-5 text-slate-400">{body}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
            <p className="mt-3 text-center text-[11px] text-slate-500">
              Automated indicators only — not a guarantee that a site is safe.
            </p>
          </div>
        </div>
      </section>

      {result ? (
        <section className="container-page relative pb-4">
          <ScanResult
            result={result}
            onReset={() => {
              setResult(null)
              setUrl('')
            }}
          />
        </section>
      ) : null}

      {/* Features */}
      <section className="container-page py-16 sm:py-24">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-signal-400">One workspace</p>
          <h2 className="mt-2 font-display text-2xl font-semibold tracking-tight text-strong sm:text-3xl">
            Everything you need to check a link and learn from it
          </h2>
          <p className="mt-3 text-sm leading-6 text-slate-400">
            LinkGuard combines inspection tools with short, practical lessons so the next suspicious message is
            easier to recognise.
          </p>
        </div>
        <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feature) => {
            const Icon = feature.icon
            return (
              <Card key={feature.title} className="surface-hover">
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-signal-500/20 bg-signal-500/10 text-signal-300">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <h3 className="mt-3 text-base font-semibold text-strong">{feature.title}</h3>
                <p className="mt-1.5 text-sm leading-6 text-slate-400">{feature.body}</p>
              </Card>
            )
          })}
        </div>
      </section>

      {/* How it works */}
      <section className="border-y border-line bg-tint-weak">
        <div className="container-page py-16 sm:py-24">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-signal-400">How it works</p>
              <h2 className="mt-2 font-display text-2xl font-semibold tracking-tight text-strong sm:text-3xl">
                From suspicious link to clear decision
              </h2>
            </div>
            <Button as={Link} to="/how-it-works" variant="secondary" size="sm">
              See the full process
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>
          <ol className="mt-9 grid gap-4 md:grid-cols-3">
            {STEPS.map((step) => (
              <li
                key={step.number}
                className="group relative overflow-hidden rounded-2xl border border-edge bg-ink-900/50 p-5 backdrop-blur transition-colors hover:border-signal-300"
              >
                <span className="pointer-events-none absolute -right-4 -top-6 font-display text-6xl font-bold text-strong/[0.04]">
                  {step.number}
                </span>
                <span className="inline-flex items-center gap-2 font-mono text-xs font-semibold text-signal-300">
                  <span className="h-1.5 w-1.5 rounded-full bg-signal-cyan" aria-hidden="true" />
                  {step.number}
                </span>
                <h3 className="mt-3 text-base font-semibold text-strong">{step.title}</h3>
                <p className="mt-1.5 text-sm leading-6 text-slate-400">{step.body}</p>
              </li>
            ))}
          </ol>
          <div className="mt-6 rounded-xl border border-amber-400/25 bg-amber-500/[0.07] p-4 text-sm leading-6 text-amber-200">
            <p className="flex items-start gap-2">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span>
                LinkGuard reports what automated checks found. It cannot promise a site is safe, and it will never
                ask for your password or bank details to run a scan.
              </span>
            </p>
          </div>
        </div>
      </section>

      {/* Education preview */}
      <section className="container-page py-16 sm:py-24">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-signal-400">Learn Center</p>
            <h2 className="mt-2 font-display text-2xl font-semibold tracking-tight text-strong sm:text-3xl">
              Build the habit, not just the check
            </h2>
          </div>
          <Button as={Link} to="/education" variant="secondary" size="sm">
            Browse all lessons
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        </div>
        <div className="mt-9 grid gap-4 md:grid-cols-3">
          {(articles?.items || []).map((article) => (
            <Link
              key={article.id}
              to={`/education/${article.slug}`}
              className="surface surface-hover group flex flex-col p-5"
            >
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="accent">{article.category_name}</Badge>
                <Badge tone="neutral">{article.difficulty}</Badge>
              </div>
              <h3 className="mt-3 text-base font-semibold leading-6 text-strong transition-colors group-hover:text-signal-200">
                {article.title}
              </h3>
              <p className="mt-2 line-clamp-3 flex-1 text-sm leading-6 text-slate-400">{article.summary}</p>
              <p className="mt-3 text-xs text-slate-500">{article.reading_minutes} min read</p>
            </Link>
          ))}
          {!articles?.items?.length ? (
            <p className="text-sm text-slate-500">Lessons are being prepared. Check back shortly.</p>
          ) : null}
        </div>
      </section>

      {/* Threat watch preview */}
      <section className="relative overflow-hidden border-y border-line">
        <div
          className="pointer-events-none absolute inset-0 bg-[radial-gradient(900px_420px_at_50%_-10%,rgba(59,130,246,0.14),transparent_65%)]"
          aria-hidden="true"
        />
        <div className="container-page relative py-16 sm:py-24">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.2em] text-signal-400">
                <Radar className="h-3.5 w-3.5" aria-hidden="true" />
                Threat Watch
              </p>
              <h2 className="mt-2 font-display text-2xl font-semibold tracking-tight text-strong sm:text-3xl">
                Reviewed advisories, with precautions
              </h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
                Each advisory records its source and verification status. Nothing here is invented to look busy.
              </p>
            </div>
            <Button as={Link} to="/app/threats" variant="accent" size="sm">
              Open Threat Watch
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>
          <div className="mt-9 grid gap-4 md:grid-cols-3">
            {(threats?.items || []).map((threat) => (
              <article
                key={threat.id}
                className="rounded-2xl border border-edge bg-ink-900/60 p-5 backdrop-blur transition-colors hover:border-signal-300"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={SEVERITY_TONES[threat.severity] || 'neutral'}>{threat.severity}</Badge>
                  <span className="text-[11px] uppercase tracking-wide text-slate-500">{threat.category}</span>
                </div>
                <h3 className="mt-3 text-sm font-semibold leading-6 text-strong">{threat.title}</h3>
                <p className="mt-2 line-clamp-3 text-xs leading-5 text-slate-400">{threat.summary}</p>
                <p className="mt-3 text-[11px] text-slate-500">
                  {threat.source_name} · {formatDate(threat.published_at)}
                </p>
              </article>
            ))}
            {!threats?.items?.length ? (
              <p className="text-sm text-slate-500">No advisories have been published yet.</p>
            ) : null}
          </div>
        </div>
      </section>

      {/* Premium */}
      <section className="container-page py-16 sm:py-24">
        <div className="grid gap-6 lg:grid-cols-[1fr_1.1fr] lg:items-center">
          <div>
            <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.2em] text-signal-400">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Premium
            </p>
            <h2 className="mt-2 font-display text-2xl font-semibold tracking-tight text-strong sm:text-3xl">
              Deeper inspection when you need it
            </h2>
            <p className="mt-3 text-sm leading-6 text-slate-400">
              Premium adds deeper technical detail, AI-assisted explanations and longer history. Checkout uses
              Paystack, and the server verifies every payment before access changes. There is no automatic charge.
            </p>
            <ul className="mt-4 space-y-2 text-sm text-slate-300">
              {[
                'Full-access trial for every new account',
                'AI explanations of scan results',
                'Deeper technical inspection',
                'No automatic renewal',
              ].map(
                (item) => (
                  <li key={item} className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-mint-400" aria-hidden="true" />
                    {item}
                  </li>
                ),
              )}
            </ul>
            <div className="mt-5 flex flex-wrap gap-2">
              <Button as={Link} to="/app/premium" size="sm">
                View Premium plans
              </Button>
              {supportHref ? (
                <Button
                  as="a"
                  href={supportHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  variant="secondary"
                  size="sm"
                >
                  Ask on WhatsApp
                </Button>
              ) : null}
            </div>
          </div>
          <div className="glow-border rounded-2xl">
            <div className="relative overflow-hidden rounded-2xl border border-edge bg-gradient-to-br from-signal-blue/[0.14] via-ink-900 to-mint-500/[0.08] p-6">
              <div className="pointer-events-none absolute -right-10 -top-12 h-40 w-40 rounded-full bg-signal-cyan/20 blur-3xl" />
              <p className="relative text-xs font-semibold uppercase tracking-[0.18em] text-signal-300">
                Straightforward billing
              </p>
              <p className="relative mt-3 font-display text-lg font-semibold leading-7 text-strong">
                Pay on Paystack, and let the server confirm it.
              </p>
              <p className="relative mt-2 text-sm leading-6 text-slate-400">
                {config.premium_enabled
                  ? 'Premium is live. Choose a plan to open secure Paystack checkout. LinkGuard never sees your card details.'
                  : 'Premium is not active yet. Checkout stays closed until launch, so nothing can be charged.'}
              </p>
              <div className="relative mt-4 rounded-xl border border-edge bg-ink-950/50 p-4 text-xs leading-6 text-slate-300">
                LinkGuard never approves a payment automatically, never asks for your card, and never requests your
                banking password or OTP.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="border-t border-line bg-tint-weak">
        <div className="container-page max-w-3xl py-16 sm:py-24">
          <h2 className="font-display text-2xl font-semibold tracking-tight text-strong sm:text-3xl">
            Questions, answered
          </h2>
          <div className="mt-6 divide-y divide-line border-y border-line">
            {FAQS.map((item) => (
              <details key={item.q} className="group py-4">
                <summary className="flex cursor-pointer items-center justify-between gap-4 text-sm font-medium text-slate-200 marker:content-none transition-colors hover:text-strong">
                  {item.q}
                  <ChevronDown
                    className="h-4 w-4 shrink-0 text-slate-500 transition-transform group-open:rotate-180"
                    aria-hidden="true"
                  />
                </summary>
                <p className="mt-2 pr-8 text-sm leading-6 text-slate-400">{item.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="container-page py-16 sm:py-24">
        <div className="glow-border rounded-2xl">
          <div className="relative overflow-hidden rounded-2xl border border-edge bg-gradient-to-r from-signal-blue/20 via-ink-900 to-mint-500/[0.12] px-6 py-10 sm:px-10">
            <div className="pointer-events-none absolute inset-0 cyber-grid opacity-60" aria-hidden="true" />
            <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
              <div>
                <h2 className="font-display text-2xl font-semibold text-strong">Make checking a habit.</h2>
                <p className="mt-2 max-w-xl text-sm leading-6 text-slate-300">
                  Create a free account to save scans, follow lessons and track your quiz progress. No payment details
                  required.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {session ? (
                  <Button as={Link} to="/app/dashboard" variant="accent" size="lg">
                    Open your dashboard
                  </Button>
                ) : (
                  <>
                    <Button as={Link} to="/register" variant="accent" size="lg">
                      Create free account
                    </Button>
                    <Button as={Link} to="/signin" variant="secondary" size="lg">
                      Sign in
                    </Button>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
