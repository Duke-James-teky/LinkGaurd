import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Check, Link2, Loader2, Radar, ScanSearch, ShieldAlert, ShieldCheck } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Button, Card, Input, SectionHeading } from '../../components/ui'
import ScanDetailView from '../../components/ScanDetailView'

const CHECKS = [
  'Validating the destination and blocking private networks',
  'Checking domain registration and DNS records',
  'Tracing redirects with per-hop validation',
  'Reviewing page content and impersonation signals',
  'Combining weighted indicators into a risk score',
]

export default function Scanner() {
  const [url, setUrl] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [step, setStep] = useState(0)

  const scan = useMutation({
    mutationFn: (target) => api.post('/scans', { url: target }),
    onSuccess: (data) => {
      setResult(data)
      setError('')
    },
    onError: (err) => setError(err.message || 'The scan could not be completed.'),
  })

  useEffect(() => {
    if (!scan.isPending) {
      setStep(0)
      return undefined
    }
    const id = setInterval(() => {
      setStep((current) => (current + 1) % CHECKS.length)
    }, 1100)
    return () => clearInterval(id)
  }, [scan.isPending])

  const submit = (event) => {
    event.preventDefault()
    const value = url.trim()
    if (!value) {
      setError('Paste a link to scan first.')
      return
    }
    setError('')
    setResult(null)
    scan.mutate(value)
  }

  const reset = () => {
    setResult(null)
    setUrl('')
    setError('')
  }

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Link Scanner"
        title="Inspect a link before you click"
        description="Paste a full URL. LinkGuard validates it, inspects the domain and redirects, and explains what affected the score."
      />

      <div className="glow-border overflow-hidden rounded-2xl">
        <div className="relative overflow-hidden rounded-2xl border border-edge bg-ink-900/60 p-5 backdrop-blur-xl sm:p-6">
          <div className="pointer-events-none absolute inset-0 cyber-grid opacity-50" aria-hidden="true" />
          <div
            className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-signal-cyan/15 blur-[80px]"
            aria-hidden="true"
          />

          <form onSubmit={submit} className="relative">
            <div className="flex items-center justify-between gap-3">
              <label htmlFor="scan-url" className="text-sm font-medium text-slate-200">
                Link to scan
              </label>
              <span className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-signal-300">
                <span className="status-dot" aria-hidden="true" />
                Engine ready
              </span>
            </div>

            <div className="mt-3 flex flex-col gap-2 sm:flex-row">
              <div className="relative flex-1">
                <Link2
                  className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                  aria-hidden="true"
                />
                <Input
                  id="scan-url"
                  type="text"
                  inputMode="url"
                  autoComplete="off"
                  placeholder="https://example.com/account/verify"
                  value={url}
                  onChange={(event) => setUrl(event.target.value)}
                  maxLength={2048}
                  className="h-12 pl-10 text-base"
                  disabled={scan.isPending}
                />
              </div>
              <Button type="submit" variant="accent" size="lg" className="shrink-0" loading={scan.isPending}>
                {!scan.isPending ? <ScanSearch className="h-4 w-4" aria-hidden="true" /> : null}
                {scan.isPending ? 'Scanning…' : 'Scan link'}
              </Button>
              {result ? (
                <Button type="button" variant="secondary" size="lg" className="shrink-0" onClick={reset}>
                  New scan
                </Button>
              ) : null}
            </div>
            <p className="mt-2.5 flex items-start gap-1.5 text-xs leading-5 text-slate-500">
              <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Only http and https links on ports 80 and 443 are accepted. LinkGuard never opens the destination in
              your browser.
            </p>
          </form>

          {error ? (
            <Alert tone="danger" className="relative mt-4">
              {error}
            </Alert>
          ) : null}

          {scan.isPending ? (
            <div
              className="relative mt-5 overflow-hidden rounded-xl border border-accent-400/25 bg-accent-400/[0.04] p-4"
              role="status"
              aria-live="polite"
            >
              <div className="pointer-events-none absolute inset-0 scanline" aria-hidden="true" />
              <div className="pointer-events-none absolute inset-x-0 top-0 h-16 animate-scan scan-beam" aria-hidden="true" />

              <div className="relative flex items-center gap-3">
                <span className="relative flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-accent-400/30">
                  <span className="absolute inset-0 animate-ping-slow rounded-full border border-accent-400/50" aria-hidden="true" />
                  <Radar className="h-5 w-5 animate-spin-slow text-accent-300" aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="flex items-center gap-2 text-sm font-semibold text-strong">
                    <Loader2 className="h-4 w-4 animate-spin text-accent-300" aria-hidden="true" />
                    Running checks…
                  </p>
                  <p className="mt-0.5 truncate text-xs text-slate-400">
                    Inspecting signals in sequence. Deep checks can take a few seconds.
                  </p>
                </div>
              </div>

              <div className="relative mt-4 h-1 overflow-hidden rounded-full bg-tint-strong">
                <div className="h-full w-1/3 animate-sweep rounded-full bg-gradient-to-r from-transparent via-accent-400 to-transparent" />
              </div>

              <ul className="relative mt-4 space-y-2">
                {CHECKS.map((check, index) => {
                  const done = index < step
                  const active = index === step
                  return (
                    <li
                      key={check}
                      className={`flex items-center gap-2 text-xs transition-colors ${
                        done ? 'text-slate-400' : active ? 'text-strong' : 'text-slate-500'
                      }`}
                    >
                      <span
                        className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full border ${
                          done
                            ? 'border-mint-400/50 bg-mint-500/20 text-mint-300'
                            : active
                              ? 'border-accent-400 bg-accent-400/15 text-accent-200'
                              : 'border-edge text-slate-600'
                        }`}
                      >
                        {done ? (
                          <Check className="h-2.5 w-2.5" aria-hidden="true" />
                        ) : (
                          <span
                            className={`h-1 w-1 rounded-full ${active ? 'animate-pulse bg-accent-300' : 'bg-slate-600'}`}
                            aria-hidden="true"
                          />
                        )}
                      </span>
                      {check}
                    </li>
                  )
                })}
              </ul>
            </div>
          ) : null}
        </div>
      </div>

      {result ? (
        <div className="animate-fade-up">
          <ScanDetailView scan={result} />
          <div className="mt-4 flex flex-wrap gap-2">
            <Button variant="secondary" onClick={reset}>
              Scan another link
            </Button>
          </div>
        </div>
      ) : !scan.isPending ? (
        <Card>
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <ShieldCheck className="h-4 w-4 text-mint-400" aria-hidden="true" />
            What this scan checks
          </h2>
          <ul className="mt-3 grid gap-2 text-sm text-slate-400 sm:grid-cols-2">
            {CHECKS.map((check) => (
              <li key={check} className="flex gap-2">
                <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-signal-cyan/70" aria-hidden="true" />
                {check}
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs leading-5 text-slate-500">
            Results are time-stamped indicators, not a guarantee. If a check is unavailable it is listed in the
            report instead of being silently skipped.
          </p>
        </Card>
      ) : null}
    </div>
  )
}
