import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Download,
  ExternalLink,
  Globe2,
  MessageSquare,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import RiskScore from './RiskScore'
import WebsitePreview from './WebsitePreview'
import ScreenshotViewer from './ScreenshotViewer'
import { Alert, Badge, Button, Card, Field, Modal, Select, Textarea } from './ui'
import { api } from '../lib/api'
import { downloadScanReport } from '../lib/download'
import { formatDateTime, RISK_TONES, SEVERITY_TONES, riskTone, truncate } from '../lib/format'
import { useToast } from '../context/ToastContext'
import { useConfig } from '../context/ConfigContext'

function TechnicalValue({ value }) {
  if (value === null || value === undefined || value === '') return <span className="text-slate-400">—</span>
  if (typeof value === 'object') {
    return <span className="break-all font-mono text-xs">{JSON.stringify(value)}</span>
  }
  return <span className="break-words">{String(value)}</span>
}

function FeedbackModal({ open, onClose, scan }) {
  const toast = useToast()
  const [category, setCategory] = useState('false_positive')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (message.trim().length < 10) {
      setError('Please describe the issue in at least 10 characters.')
      return
    }
    setSubmitting(true)
    try {
      const ticket = await api.post(`/scans/${scan.id}/feedback`, {
        category,
        message: message.trim(),
      })
      toast.success(`Thanks — ticket ${ticket.ticket_number} was created.`)
      setMessage('')
      onClose()
    } catch (err) {
      setError(err.message || 'The feedback could not be submitted.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Report a problem with this result"
      description={`Scan of ${scan.domain}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" form="scan-feedback-form" loading={submitting}>
            Submit feedback
          </Button>
        </>
      }
    >
      <form id="scan-feedback-form" onSubmit={submit}>
        {error ? <Alert tone="danger" className="mb-4">{error}</Alert> : null}
        <Field label="What kind of problem is it?" htmlFor="feedback-category">
          <Select id="feedback-category" value={category} onChange={(event) => setCategory(event.target.value)}>
            <option value="false_positive">False positive — the link looks safer than reported</option>
            <option value="false_negative">False negative — a threat was missed</option>
            <option value="general">Something else about this result</option>
          </Select>
        </Field>
        <Field
          label="Details"
          htmlFor="feedback-message"
          hint="Do not include passwords, OTPs or card details."
          required
        >
          <Textarea
            id="feedback-message"
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            maxLength={2000}
            required
            placeholder="What did you expect, and what did the scan report?"
          />
        </Field>
      </form>
    </Modal>
  )
}

export default function ScanDetailView({ scan, showBack = false, onDelete }) {
  const toast = useToast()
  const { config } = useConfig()
  const [feedbackOpen, setFeedbackOpen] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const tone = riskTone(scan.risk_band)
  const findings = scan.findings || []
  const redirects = scan.redirects || []
  const threatIntel = scan.threat_intel || []
  const domain = scan.domain_intelligence
  const technical = scan.technical || {}

  const handleDownload = async () => {
    setDownloading(true)
    try {
      await downloadScanReport(scan.id)
      toast.success('Report downloaded.')
    } catch (error) {
      toast.error(error.message || 'The report could not be downloaded.')
    } finally {
      setDownloading(false)
    }
  }

  return (
    <div className="space-y-4">
      {showBack ? (
        <Link
          to="/app/history"
          className="inline-flex items-center gap-1.5 text-sm text-slate-400 transition-colors hover:text-strong"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to scan history
        </Link>
      ) : null}

      <Card className={`border ${tone.border}`}>
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={tone.badge}>{scan.verdict_label || tone.label}</Badge>
              <Badge tone="neutral">{scan.status?.replaceAll('_', ' ')}</Badge>
              <span className="text-xs text-slate-500">{formatDateTime(scan.created_at)}</span>
            </div>
            <h1 className="mt-2 break-words text-xl font-semibold text-slate-800 sm:text-2xl">{scan.domain}</h1>
            <p className="mt-1 break-all font-mono text-xs leading-5 text-slate-500">
              {scan.normalized_url || scan.target_url}
            </p>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-700">{scan.summary}</p>
            {scan.final_url && scan.final_url !== scan.normalized_url ? (
              <p className="mt-2 break-all text-xs text-slate-500">
                Final destination: <span className="font-mono">{truncate(scan.final_url, 120)}</span>
              </p>
            ) : null}
          </div>
          <RiskScore score={scan.risk_score} band={scan.risk_band} size={136} />
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-line pt-4">
          <Button size="sm" onClick={handleDownload} loading={downloading}>
            <Download className="h-4 w-4" aria-hidden="true" />
            Download PDF report
          </Button>
          <Button as={Link} to={`/app/assistant?scan=${scan.id}`} size="sm" variant="secondary">
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            Explain this result
          </Button>
          <WebsitePreview scan={scan} />
          <Button size="sm" variant="secondary" onClick={() => setFeedbackOpen(true)}>
            <MessageSquare className="h-4 w-4" aria-hidden="true" />
            Report a problem
          </Button>
          {onDelete ? (
            <Button size="sm" variant="ghost" className="text-red-300 hover:bg-red-500/10 hover:text-red-200" onClick={onDelete}>
              Delete scan
            </Button>
          ) : null}
          <span className="ml-auto text-xs text-slate-500">
            {scan.duration_ms ? `${(scan.duration_ms / 1000).toFixed(1)}s` : ''}
          </span>
        </div>
      </Card>

      {scan.error_message ? <Alert tone="warning" title="Partial result">{scan.error_message}</Alert> : null}

      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-800">Page evidence</h2>
            <p className="mt-1 max-w-2xl text-xs leading-5 text-slate-500">
              Read the content LinkGuard retrieved, and capture a temporary image of the page. Neither action
              opens the destination in your browser or submits anything to it.
            </p>
          </div>
          <div className="shrink-0">
            <ScreenshotViewer scan={scan} available={config.screenshot_available} />
          </div>
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-800">Findings ({findings.length})</h2>
          {findings.length === 0 ? (
            <p className="mt-2 flex items-start gap-2 rounded-lg border border-emerald-400/25 bg-emerald-400/[0.07] p-3 text-sm text-emerald-200">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              No automated indicators were detected by the checks that completed.
            </p>
          ) : (
            <ul className="mt-3 space-y-3">
              {findings.map((finding) => (
                <li key={finding.id} className="rounded-xl border border-line bg-tint-weak p-3.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={SEVERITY_TONES[finding.severity] || 'neutral'}>{finding.severity}</Badge>
                    <span className="text-xs text-slate-500">{finding.category.replaceAll('_', ' ')}</span>
                    {finding.score_impact ? (
                      <span className="ml-auto font-mono text-xs text-slate-500">+{finding.score_impact}</span>
                    ) : null}
                  </div>
                  <p className="mt-1.5 text-sm font-medium text-slate-800">{finding.title}</p>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{finding.description}</p>
                  {finding.recommendation ? (
                    <p className="mt-1.5 text-xs leading-5 text-slate-500">
                      <span className="font-medium text-slate-700">Recommendation:</span> {finding.recommendation}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </Card>

        <div className="space-y-4">
          <Card>
            <h2 className="text-sm font-semibold text-slate-800">What to do next</h2>
            {scan.recommendations?.length ? (
              <ul className="mt-2 space-y-2 text-sm leading-6 text-slate-700">
                {scan.recommendations.map((item, index) => (
                  <li key={index} className="flex gap-2">
                    <ArrowRight className="mt-1 h-3.5 w-3.5 shrink-0 text-accent-600" aria-hidden="true" />
                    {item}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-sm text-slate-600">
                Continue with normal caution. Do not enter credentials unless you reached the site independently.
              </p>
            )}
            <p className="mt-3 flex items-start gap-2 rounded-lg border border-amber-400/25 bg-amber-500/[0.07] p-2.5 text-xs leading-5 text-amber-200">
              <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Automated indicators only. This is not a guarantee that the destination is safe.
            </p>
          </Card>

          <Card>
            <h2 className="flex items-center gap-1.5 text-sm font-semibold text-slate-800">
              <Globe2 className="h-4 w-4 text-accent-700" aria-hidden="true" />
              Domain intelligence
            </h2>
            {domain ? (
              <dl className="mt-3 space-y-2 text-xs">
                {[
                  ['Domain', domain.domain],
                  ['Registrar', domain.registrar],
                  ['Registered', domain.registered_at ? formatDateTime(domain.registered_at) : null],
                  ['Age (days)', domain.age_days],
                  ['Expires', domain.expires_at ? formatDateTime(domain.expires_at) : null],
                  ['RDAP available', domain.rdap_available ? 'Yes' : 'No'],
                  ['DNS available', domain.dns_available ? 'Yes' : 'No'],
                ].map(([label, value]) => (
                  <div key={label} className="flex justify-between gap-3 border-b border-line pb-1.5">
                    <dt className="text-slate-500">{label}</dt>
                    <dd className="text-right font-medium text-slate-800">
                      <TechnicalValue value={value} />
                    </dd>
                  </div>
                ))}
                {domain.nameservers?.length ? (
                  <div className="pt-1">
                    <dt className="text-slate-500">Nameservers</dt>
                    <dd className="mt-1 space-y-0.5 font-mono text-[11px] text-slate-700">
                      {domain.nameservers.map((item, index) => (
                        <p key={index}>{String(item)}</p>
                      ))}
                    </dd>
                  </div>
                ) : null}
              </dl>
            ) : (
              <p className="mt-2 text-xs text-slate-500">No domain record was available for this scan.</p>
            )}
          </Card>

          <Card>
            <h2 className="flex items-center gap-1.5 text-sm font-semibold text-slate-800">
              <ShieldCheck className="h-4 w-4 text-accent-700" aria-hidden="true" />
              Threat intelligence
            </h2>
            {threatIntel.length ? (
              <ul className="mt-2 space-y-2 text-xs">
                {threatIntel.map((item) => (
                  <li key={item.provider} className="rounded-xl border border-line bg-tint-weak p-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-slate-800">{item.provider.replaceAll('_', ' ')}</span>
                      <Badge tone={item.malicious ? 'danger' : item.status === 'ok' ? 'success' : 'neutral'}>
                        {item.malicious ? 'Flagged' : item.status}
                      </Badge>
                    </div>
                    {item.detail ? <p className="mt-1 leading-5 text-slate-600">{item.detail}</p> : null}
                    {item.total_engines ? (
                      <p className="mt-1 text-slate-500">
                        {item.detections || 0} of {item.total_engines} engines flagged this domain.
                      </p>
                    ) : null}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-xs leading-5 text-slate-500">
                No external threat feed was configured or returned a result for this scan. That is not evidence of
                safety.
              </p>
            )}
          </Card>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Redirect chain ({redirects.length})</h2>
          {redirects.length ? (
            <ol className="mt-3 space-y-2">
              {redirects.map((hop) => (
                <li key={hop.hop_index} className="rounded-xl border border-line bg-tint-weak p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-slate-700">Hop {hop.hop_index + 1}</span>
                    <div className="flex items-center gap-1.5">
                      {hop.status_code ? <Badge tone="neutral">{hop.status_code}</Badge> : null}
                      {hop.blocked ? <Badge tone="danger">Blocked</Badge> : null}
                    </div>
                  </div>
                  <p className="mt-1 break-all font-mono leading-5 text-slate-600">{hop.from_url}</p>
                  <p className="break-all font-mono leading-5 text-slate-500">→ {hop.to_url}</p>
                  {hop.block_reason ? <p className="mt-1 text-red-700">{hop.block_reason}</p> : null}
                </li>
              ))}
            </ol>
          ) : (
            <p className="mt-2 text-sm text-slate-600">No redirects were followed.</p>
          )}
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Technical details</h2>
          <dl className="mt-3 divide-y divide-line text-xs">
            {[
              ['Domain', scan.domain],
              ['Scheme', scan.scheme],
              ['Final URL', scan.final_url],
              ['Duration', `${scan.duration_ms} ms`],
              ...Object.entries(technical),
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between gap-4 py-1.5">
                <dt className="shrink-0 text-slate-500">{label.replaceAll('_', ' ')}</dt>
                <dd className="text-right font-medium text-slate-800">
                  <TechnicalValue value={value} />
                </dd>
              </div>
            ))}
          </dl>
          {scan.checks_performed?.length ? (
            <div className="mt-3">
              <p className="text-xs font-medium text-slate-600">Checks performed</p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {scan.checks_performed.map((check, index) => (
                  <Badge key={index} tone="success">
                    {typeof check === 'string' ? check.replaceAll('_', ' ') : JSON.stringify(check)}
                  </Badge>
                ))}
              </div>
            </div>
          ) : null}
          {scan.unavailable_checks?.length ? (
            <div className="mt-3">
              <p className="text-xs font-medium text-slate-600">Checks unavailable</p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {scan.unavailable_checks.map((check, index) => (
                  <Badge key={index} tone="neutral">
                    {typeof check === 'string' ? check.replaceAll('_', ' ') : JSON.stringify(check)}
                  </Badge>
                ))}
              </div>
            </div>
          ) : null}
        </Card>
      </div>

      <FeedbackModal open={feedbackOpen} onClose={() => setFeedbackOpen(false)} scan={scan} />
    </div>
  )
}
