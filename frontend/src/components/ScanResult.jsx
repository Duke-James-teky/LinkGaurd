import { Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, ExternalLink, Info, ShieldAlert, XCircle } from 'lucide-react'
import RiskScore from './RiskScore'
import { Badge, Button, Card } from './ui'
import { RISK_TONES, SEVERITY_TONES, riskTone, truncate } from '../lib/format'

export default function ScanResult({ result, savedScanId, onReset, compact = false }) {
  if (!result) return null
  const tone = riskTone(result.risk_band)
  const findings = result.findings || []
  const recommendations = result.recommendations || []
  const unavailable = result.unavailable_checks || []

  return (
    <Card className={`animate-fade-up border ${tone.border}`}>
      <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={tone.badge}>{result.verdict_label || tone.label}</Badge>
            <span className="text-xs text-slate-500">
              {result.duration_ms ? `${(result.duration_ms / 1000).toFixed(1)}s` : 'Completed'}
            </span>
            {result.status && result.status !== 'completed' ? (
              <Badge tone="neutral">{result.status.replaceAll('_', ' ')}</Badge>
            ) : null}
          </div>
          <h2 className="mt-2 break-words text-lg font-semibold text-slate-800">{result.domain}</h2>
          <p className="mt-1 break-all font-mono text-xs text-slate-500">
            {truncate(result.normalized_url || '', 110)}
          </p>
          <p className="mt-3 text-sm leading-6 text-slate-700">{result.summary}</p>
        </div>
        <RiskScore score={result.risk_score} band={result.risk_band} size={128} />
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Findings</h3>
          {findings.length === 0 ? (
            <div className="mt-2 flex items-start gap-2 rounded-lg border border-emerald-400/25 bg-emerald-400/[0.07] p-3 text-sm text-emerald-200">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              No automated indicators were detected in the checks that completed.
            </div>
          ) : (
            <ul className="mt-2 space-y-2">
              {findings.slice(0, compact ? 4 : 8).map((finding) => (
                <li key={finding.id || finding.code} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={SEVERITY_TONES[finding.severity] || 'neutral'}>{finding.severity}</Badge>
                    <p className="text-sm font-medium text-slate-800">{finding.title}</p>
                  </div>
                  <p className="mt-1 text-xs leading-5 text-slate-600">{finding.description}</p>
                  {finding.recommendation ? (
                    <p className="mt-1 text-xs leading-5 text-slate-500">
                      <span className="font-medium text-slate-700">What to do:</span> {finding.recommendation}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="space-y-4">
          {recommendations.length ? (
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Recommended next steps
              </h3>
              <ul className="mt-2 space-y-1.5 text-sm text-slate-700">
                {recommendations.slice(0, 5).map((item, index) => (
                  <li key={index} className="flex gap-2">
                    <span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${tone.bg}`} aria-hidden="true" />
                    <span className="leading-5">{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {unavailable.length ? (
            <p className="flex items-start gap-2 rounded-lg border border-white/[0.07] bg-white/[0.03] p-3 text-xs leading-5 text-slate-400">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Some optional checks were unavailable: {unavailable.join(', ')}. The result reflects only the checks
              that completed.
            </p>
          ) : null}

          {result.disclaimer ? (
            <p className="flex items-start gap-2 rounded-lg border border-amber-400/25 bg-amber-500/[0.07] p-3 text-xs leading-5 text-amber-200">
              <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {result.disclaimer}
            </p>
          ) : null}
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-white/[0.07] pt-4">
        {savedScanId ? (
          <Button as={Link} to={`/app/history/${savedScanId}`} size="sm">
            View full report
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        ) : (
          <Button as={Link} to="/register" size="sm">
            Create a free account to save scans
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        )}
        {onReset ? (
          <Button variant="secondary" size="sm" onClick={onReset}>
            Scan another link
          </Button>
        ) : null}
        <span className="ml-auto inline-flex items-center gap-1 text-xs text-slate-500">
          <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
          Never enter credentials based on a scan alone
        </span>
      </div>
    </Card>
  )
}
