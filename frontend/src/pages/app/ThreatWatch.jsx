import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ExternalLink, Radar, Search, ShieldCheck } from 'lucide-react'
import { api } from '../../lib/api'
import Markdown from '../../components/Markdown'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingBlock,
  Modal,
  Pagination,
  SectionHeading,
  Select,
} from '../../components/ui'
import { formatDate, SEVERITY_TONES } from '../../lib/format'

export default function ThreatWatch() {
  const [severity, setSeverity] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState(null)

  const params = new URLSearchParams({ page: String(page), page_size: '9' })
  if (severity) params.set('severity', severity)
  if (term) params.set('search', term)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['threats', page, severity, term],
    queryFn: () => api.get(`/threats?${params.toString()}`),
    keepPreviousData: true,
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Threat Watch"
        title="Current threats, with precautions"
        description="Advisories show their source and verification status. Use them to recognise patterns, not to scare yourself."
      />

      <div className="flex flex-col gap-2 sm:flex-row">
        <form
          onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
          className="flex flex-1 gap-2"
        >
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search advisories"
              aria-label="Search advisories"
              className="pl-9"
            />
          </div>
          <Button type="submit" variant="secondary">Search</Button>
        </form>
        <Select
          value={severity}
          onChange={(event) => { setSeverity(event.target.value); setPage(1) }}
          aria-label="Filter by severity"
          className="sm:w-44"
        >
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </Select>
      </div>

      {isLoading ? <LoadingBlock label="Loading advisories…" rows={4} /> : null}
      {isError ? <Alert tone="danger" title="Advisories could not be loaded">{error?.message}</Alert> : null}

      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState
          icon={Radar}
          title={term || severity ? 'No advisories match those filters' : 'No advisories published yet'}
          description={
            term || severity
              ? 'Try a different search or clear the severity filter.'
              : 'Reviewed advisories will appear here when they are published.'
          }
          action={
            term || severity ? (
              <Button variant="secondary" onClick={() => { setSearch(''); setTerm(''); setSeverity(''); setPage(1) }}>
                Clear filters
              </Button>
            ) : null
          }
        />
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {(data?.items || []).map((threat) => (
          <button
            key={threat.id}
            type="button"
            onClick={() => setSelected(threat)}
            className="flex flex-col rounded-2xl border border-edge bg-white/[0.045] p-5 text-left shadow-card transition hover:border-accent-300 hover:shadow-panel"
          >
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={SEVERITY_TONES[threat.severity] || 'neutral'}>{threat.severity}</Badge>
              <span className="text-[11px] uppercase tracking-wide text-slate-500">{threat.category}</span>
              {threat.is_verified ? (
                <ShieldCheck className="ml-auto h-4 w-4 text-emerald-600" aria-label="Verified advisory" />
              ) : null}
            </div>
            <h2 className="mt-2 text-sm font-semibold leading-6 text-slate-800">{threat.title}</h2>
            <p className="mt-1.5 line-clamp-3 flex-1 text-xs leading-5 text-slate-600">{threat.summary}</p>
            <p className="mt-3 text-[11px] text-slate-500">
              {threat.source_name} · {formatDate(threat.published_at)}
            </p>
          </button>
        ))}
      </div>

      <Pagination
        page={page}
        pages={data?.pagination?.pages || 1}
        onChange={(next) => { setPage(next); window.scrollTo(0, 0) }}
      />

      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={selected?.title || ''}
        description={selected ? `${selected.category} · ${selected.source_name}` : ''}
        size="lg"
        footer={
          <>
            {selected?.source_url ? (
              <Button
                as="a"
                href={selected.source_url}
                target="_blank"
                rel="noopener noreferrer"
                variant="secondary"
                size="sm"
              >
                <ExternalLink className="h-4 w-4" aria-hidden="true" />
                Original source
              </Button>
            ) : null}
            <Button size="sm" onClick={() => setSelected(null)}>Close</Button>
          </>
        }
      >
        {selected ? (
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={SEVERITY_TONES[selected.severity] || 'neutral'}>{selected.severity}</Badge>
              {selected.is_verified ? <Badge tone="success">Verified</Badge> : <Badge tone="neutral">Unverified</Badge>}
              <span className="text-xs text-slate-500">{formatDate(selected.published_at)}</span>
            </div>
            <p className="mt-3 text-sm font-medium leading-6 text-slate-800">{selected.summary}</p>
            {selected.content ? (
              <div className="mt-3">
                <Markdown content={selected.content} />
              </div>
            ) : null}
            {selected.precautions?.length ? (
              <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">Precautions</p>
                <ul className="mt-2 space-y-1.5 text-sm leading-6 text-emerald-900">
                  {selected.precautions.map((item, index) => (
                    <li key={index} className="flex gap-2">
                      <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-500" aria-hidden="true" />
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            <p className="mt-3 text-xs text-slate-500">
              Advisories are educational. Verify details with the original source before acting.
            </p>
          </div>
        ) : null}
      </Modal>
    </div>
  )
}
