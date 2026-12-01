import { useQuery } from '@tanstack/react-query'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ClipboardList,
  CreditCard,
  MessageSquare,
  ScanSearch,
  TrendingUp,
  Users,
} from 'lucide-react'
import { api } from '../../lib/api'
import { formatDateTime, formatNaira, SEVERITY_TONES } from '../../lib/format'
import {
  CHART_AXIS_TICK,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_STYLE,
  VERDICT_COLORS,
} from '../../lib/charts'
import { Alert, Badge, Card, LoadingBlock, StatCard } from '../../components/ui'

const VERDICT_LABELS = {
  dangerous: 'Dangerous',
  suspicious: 'Suspicious',
  likely_safe: 'Likely safe',
  no_major_threats: 'No major threats',
  unable_to_determine: 'Undetermined',
}

export default function AdminOverview() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'overview'],
    queryFn: () => api.get('/admin/overview'),
    refetchInterval: 120_000,
  })

  if (isLoading) return <LoadingBlock label="Loading platform statistics…" rows={5} />
  if (isError || !data) {
    return <Alert tone="danger" title="Statistics could not be loaded">{error?.message}</Alert>
  }

  const verdictData = Object.entries(data.scans.verdict_distribution || {})
    .filter(([, value]) => value > 0)
    .map(([key, value]) => ({
      name: VERDICT_LABELS[key] || key.replaceAll('_', ' '),
      value,
      key,
    }))

  const featureData = (data.feature_usage || []).map((item) => ({
    name: item.feature.replaceAll('_', ' '),
    count: item.count,
  }))

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-mint-400">Administration</p>
          <h1 className="mt-1 font-display text-2xl font-semibold tracking-tight text-white">Platform overview</h1>
          <p className="mt-1 text-sm text-slate-400">
            Live counts from the database. Generated {formatDateTime(data.generated_at)}.
          </p>
        </div>
        <Badge tone={data.premium.premium_enabled ? 'success' : 'neutral'}>
          Premium {data.premium.premium_enabled ? 'enabled' : 'disabled'}
        </Badge>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Users"
          value={data.users.total}
          hint={`${data.users.new_last_7_days} new in 7 days · ${data.users.admins} admin(s)`}
          icon={Users}
        />
        <StatCard
          label="Scans"
          value={data.scans.total}
          hint={`${data.scans.last_7_days} in the last 7 days`}
          icon={ScanSearch}
        />
        <StatCard
          label="Average risk"
          value={`${Math.round(data.scans.average_risk_score)}/100`}
          hint="Across all saved scans"
          icon={TrendingUp}
        />
        <StatCard
          label="Revenue verified"
          value={formatNaira(data.premium.revenue_naira)}
          hint={`${data.premium.active_subscriptions} active subscriptions`}
          icon={CreditCard}
          tone="accent"
        />
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Unresolved feedback"
          value={data.feedback.unresolved}
          hint={`${data.feedback.total} tickets in total`}
          icon={MessageSquare}
          tone={data.feedback.unresolved ? 'warning' : 'default'}
        />
        <StatCard
          label="Pending payments"
          value={data.premium.pending_payments}
          hint="Manual verifications waiting"
          icon={CreditCard}
          tone={data.premium.pending_payments ? 'warning' : 'default'}
        />
        <StatCard
          label="Questions"
          value={data.content.questions}
          hint={`${data.content.published_questions} published · ${data.content.pending_questions} pending review`}
          icon={ClipboardList}
        />
        <StatCard
          label="Quiz accuracy"
          value={`${Math.round(data.quizzes.overall_accuracy)}%`}
          hint={`${data.quizzes.participation_users} participating users`}
          icon={TrendingUp}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Verdict distribution</h2>
          {verdictData.length ? (
            <div className="mt-2 flex flex-col items-center gap-4 sm:flex-row">
              <div className="h-52 w-52 shrink-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={verdictData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={78} strokeWidth={0}>
                      {verdictData.map((entry) => (
                        <Cell key={entry.key} fill={VERDICT_COLORS[entry.key] || '#94a3b8'} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={CHART_TOOLTIP_STYLE} itemStyle={{ color: '#e6eefb', fontSize: 12 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="w-full space-y-1.5 text-xs">
                {verdictData.map((entry) => (
                  <li key={entry.key} className="flex items-center justify-between gap-3">
                    <span className="flex items-center gap-2 text-slate-400">
                      <span
                        className="h-2.5 w-2.5 rounded-sm"
                        style={{ backgroundColor: VERDICT_COLORS[entry.key] || '#94a3b8' }}
                        aria-hidden="true"
                      />
                      {entry.name}
                    </span>
                    <span className="font-medium text-slate-800">{entry.value}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="mt-2 text-sm text-slate-500">No scans have been recorded yet.</p>
          )}
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Feature usage</h2>
          {featureData.length ? (
            <div className="mt-3 h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={featureData} margin={{ top: 4, right: 8, bottom: 4, left: -20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} vertical={false} />
                  <XAxis
                    dataKey="name"
                    tick={CHART_AXIS_TICK}
                    axisLine={{ stroke: CHART_GRID_STROKE }}
                    tickLine={false}
                    interval={0}
                    angle={-12}
                    textAnchor="end"
                    height={50}
                  />
                  <YAxis tick={CHART_AXIS_TICK} axisLine={false} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={CHART_TOOLTIP_STYLE}
                    cursor={{ fill: 'rgba(255,255,255,0.04)' }}
                    itemStyle={{ color: '#e6eefb', fontSize: 12 }}
                  />
                  <Bar dataKey="count" fill="#22d3ee" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="mt-2 text-sm text-slate-500">Feature usage appears once users start scanning and learning.</p>
          )}
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Top domains</h2>
          {data.top_domains?.length ? (
            <ul className="mt-2 divide-y divide-white/[0.07] text-sm">
              {data.top_domains.map((item) => (
                <li key={item.domain} className="flex items-center justify-between gap-2 py-2">
                  <span className="truncate font-mono text-xs text-slate-700">{item.domain}</span>
                  <span className="shrink-0 font-medium text-slate-800">{item.scans}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-slate-500">No scanned domains yet.</p>
          )}
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Content</h2>
          <dl className="mt-2 space-y-2 text-sm">
            {[
              ['Lessons', `${data.content.published_articles}/${data.content.articles} published`],
              ['Questions', `${data.content.published_questions}/${data.content.questions} published`],
              ['Pending review', data.content.pending_questions],
              ['Threat advisories', data.content.threats],
              ['Security tips', data.content.tips],
            ].map(([label, value]) => (
              <div key={label} className="flex items-center justify-between gap-2 border-b border-white/[0.07] pb-1.5">
                <dt className="text-slate-500">{label}</dt>
                <dd className="font-medium text-slate-800">{value}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Feedback by category</h2>
          {Object.keys(data.feedback.by_category || {}).length ? (
            <ul className="mt-2 space-y-1.5 text-xs">
              {Object.entries(data.feedback.by_category).map(([key, value]) => (
                <li key={key} className="flex items-center justify-between gap-2">
                  <span className="text-slate-600">{key.replaceAll('_', ' ')}</span>
                  <Badge tone="neutral">{value}</Badge>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-slate-500">No feedback has been submitted.</p>
          )}
          <h3 className="mt-4 text-xs font-medium text-slate-600">By status</h3>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {Object.entries(data.feedback.by_status || {}).map(([key, value]) => (
              <Badge key={key} tone={SEVERITY_TONES[key] || 'neutral'}>
                {key.replaceAll('_', ' ')}: {value}
              </Badge>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
