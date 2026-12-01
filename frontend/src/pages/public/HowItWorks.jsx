import { Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, CircleSlash, Clock, Database, Globe2, ServerCog, ShieldAlert } from 'lucide-react'
import { Badge, Button, Card } from '../../components/ui'
import { RISK_TONES } from '../../lib/format'

const PIPELINE = [
  {
    icon: CheckCircle2,
    title: '1. Validate the destination',
    body: 'The URL is parsed and normalised. Credentials in the URL, non-standard ports, private or loopback addresses, link-local and cloud metadata ranges are rejected before any request is made.',
  },
  {
    icon: Globe2,
    title: '2. Inspect the domain',
    body: 'RDAP and DNS provide registration age, registrar, nameservers and address records where available. Brand impersonation and typosquatting patterns are checked against the host and path.',
  },
  {
    icon: ServerCog,
    title: '3. Trace redirects safely',
    body: 'Redirects are followed one hop at a time. Each new destination is revalidated, so a short link cannot silently move into a blocked network range. The chain is recorded for the report.',
  },
  {
    icon: Database,
    title: '4. Add threat intelligence',
    body: 'If Google Safe Browsing or VirusTotal keys are configured, their verdicts are included. When a provider is not configured or unavailable, the report says so instead of pretending it was checked.',
  },
  {
    icon: ShieldAlert,
    title: '5. Score and explain',
    body: 'Weighted indicators produce a 0–100 score and a risk band. Every finding keeps its severity, evidence and recommendation so you can see why the result looks the way it does.',
  },
]

const BANDS = [
  { band: 'low', range: '0–19', meaning: 'No major automated indicators were found.' },
  { band: 'moderate', range: '20–39', meaning: 'A few weak signals. Proceed with normal caution.' },
  { band: 'suspicious', range: '40–59', meaning: 'Patterns commonly used in scams were detected. Verify independently.' },
  { band: 'high', range: '60–79', meaning: 'Strong indicators of risk. Avoid entering information.' },
  { band: 'critical', range: '80–100', meaning: 'Multiple severe indicators. Do not continue.' },
]

export default function HowItWorks() {
  return (
    <div>
      <section className="bg-navy-900">
        <div className="container-page py-14 sm:py-20">
          <p className="text-xs font-semibold uppercase tracking-widest text-accent-300">How it works</p>
          <h1 className="mt-2 max-w-3xl text-3xl font-semibold tracking-tight text-white sm:text-4xl">
            What happens between pasting a link and seeing a result
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-300 sm:text-base">
            LinkGuard runs a fixed sequence of checks, records what each one observed, and explains the score. When a
            check cannot run, that is stated in the result.
          </p>
        </div>
      </section>

      <section className="container-page py-12 sm:py-16">
        <ol className="grid gap-4 lg:grid-cols-2">
          {PIPELINE.map((step) => {
            const Icon = step.icon
            return (
              <li key={step.title} className="surface p-5">
                <div className="flex items-start gap-4">
                  <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/[0.06] text-signal-300">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <div>
                    <h2 className="text-base font-semibold text-slate-800">{step.title}</h2>
                    <p className="mt-1.5 text-sm leading-6 text-slate-600">{step.body}</p>
                  </div>
                </div>
              </li>
            )
          })}
          <li className="surface flex flex-col justify-between gap-4 border-accent-200 bg-accent-50/60 p-5">
            <div>
              <h2 className="text-base font-semibold text-slate-800">What we deliberately do not do</h2>
              <ul className="mt-2 space-y-1.5 text-sm leading-6 text-slate-700">
                <li className="flex gap-2">
                  <CircleSlash className="mt-1 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                  Open the destination in your browser, or submit forms on your behalf.
                </li>
                <li className="flex gap-2">
                  <CircleSlash className="mt-1 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                  Claim a site is safe, or replace your own judgement.
                </li>
                <li className="flex gap-2">
                  <CircleSlash className="mt-1 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                  Store anonymous scans or share your history with other users.
                </li>
                <li className="flex gap-2">
                  <Clock className="mt-1 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                  Auto-approve Premium payments. An administrator verifies every transfer.
                </li>
              </ul>
            </div>
            <Button as={Link} to="/register" size="sm" className="self-start">
              Try it with a free account
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </li>
        </ol>

        <div className="mt-10">
          <h2 className="text-xl font-semibold text-slate-800 sm:text-2xl">How to read the risk score</h2>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            Bands are a summary, not a verdict from a person. Open the findings to see the evidence behind the score.
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[560px] border-separate border-spacing-0 text-left text-sm">
              <thead>
                <tr className="text-xs uppercase tracking-wide text-slate-500">
                  <th className="border-b border-line pb-2 pr-4 font-medium">Band</th>
                  <th className="border-b border-line pb-2 pr-4 font-medium">Score</th>
                  <th className="border-b border-line pb-2 font-medium">What it generally means</th>
                </tr>
              </thead>
              <tbody>
                {BANDS.map((row) => {
                  const tone = RISK_TONES[row.band]
                  return (
                    <tr key={row.band}>
                      <td className="border-b border-white/[0.07] py-3 pr-4">
                        <Badge tone={tone.badge}>{tone.label}</Badge>
                      </td>
                      <td className="border-b border-white/[0.07] py-3 pr-4 font-mono text-xs text-slate-600">
                        {row.range}
                      </td>
                      <td className="border-b border-white/[0.07] py-3 text-slate-700">{row.meaning}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          <Card>
            <h3 className="text-sm font-semibold text-slate-800">Privacy and retention</h3>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Anonymous scans are processed and discarded. Signed-in scans are visible only to you and administrators
              performing support, and can be deleted individually or cleared entirely. PDF reports are generated on
              request and served with no-store caching.
            </p>
          </Card>
          <Card>
            <h3 className="text-sm font-semibold text-slate-800">Known limitations</h3>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Some destinations block automated requests. Domain records are not available for every TLD. Threat
              feeds are optional and depend on configured API keys. A site can change immediately after a scan, so
              treat results as time-stamped evidence.
            </p>
          </Card>
        </div>
      </section>
    </div>
  )
}
