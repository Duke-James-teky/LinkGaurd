import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowRight, History as HistoryIcon, Search, Trash2 } from 'lucide-react'
import { api } from '../../lib/api'
import { riskTone, SEVERITY_TONES, timeAgo, truncate } from '../../lib/format'
import {
  Alert,
  Badge,
  Button,
  EmptyState,
  Input,
  LoadingBlock,
  Modal,
  Pagination,
  SectionHeading,
  Select,
} from '../../components/ui'
import { SCAN_SORTS, VERDICTS } from '../../lib/constants'
import { useToast } from '../../context/ToastContext'

export default function History() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [verdict, setVerdict] = useState('')
  const [sort, setSort] = useState('newest')
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [clearOpen, setClearOpen] = useState(false)

  const params = new URLSearchParams({ page: String(page), page_size: '10', sort })
  if (term) params.set('search', term)
  if (verdict) params.set('verdict', verdict)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['scans', 'history', page, term, verdict, sort],
    queryFn: () => api.get(`/scans?${params.toString()}`),
    keepPreviousData: true,
  })

  const remove = useMutation({
    mutationFn: (id) => api.delete(`/scans/${id}`),
    onSuccess: () => {
      toast.success('Scan deleted.')
      setDeleteTarget(null)
      queryClient.invalidateQueries({ queryKey: ['scans'] })
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'stats'] })
    },
    onError: (err) => toast.error(err.message || 'The scan could not be deleted.'),
  })

  const clearAll = useMutation({
    mutationFn: () => api.delete('/scans'),
    onSuccess: (result) => {
      toast.success(result.message)
      setClearOpen(false)
      setPage(1)
      queryClient.invalidateQueries({ queryKey: ['scans'] })
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'stats'] })
    },
    onError: (err) => toast.error(err.message || 'History could not be cleared.'),
  })

  const submitSearch = (event) => {
    event.preventDefault()
    setPage(1)
    setTerm(search.trim())
  }

  const scans = data?.items || []

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Scan History"
        title="Everything you have checked"
        description="Search, filter and revisit saved scans. Deleting a scan removes its report from your account."
        action={
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setClearOpen(true)}
            disabled={!scans.length}
            className="text-red-700"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
            Clear history
          </Button>
        }
      />

      <form onSubmit={submitSearch} className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by URL or domain"
            aria-label="Search scans"
            className="pl-9"
          />
        </div>
        <Select
          value={verdict}
          onChange={(event) => { setVerdict(event.target.value); setPage(1) }}
          aria-label="Filter by verdict"
          className="sm:w-52"
        >
          <option value="">All verdicts</option>
          {VERDICTS.map((item) => (
            <option key={item.value} value={item.value}>{item.label}</option>
          ))}
        </Select>
        <Select
          value={sort}
          onChange={(event) => { setSort(event.target.value); setPage(1) }}
          aria-label="Sort scans"
          className="sm:w-44"
        >
          {SCAN_SORTS.map((item) => (
            <option key={item.value} value={item.value}>{item.label}</option>
          ))}
        </Select>
        <Button type="submit" variant="secondary">Search</Button>
      </form>

      {isLoading ? <LoadingBlock label="Loading scan history…" rows={5} /> : null}
      {isError ? <Alert tone="danger" title="History could not be loaded">{error?.message}</Alert> : null}

      {!isLoading && !isError && scans.length === 0 ? (
        <EmptyState
          icon={HistoryIcon}
          title={term || verdict ? 'No scans match those filters' : 'Your history is empty'}
          description={
            term || verdict
              ? 'Try a different search or clear the filters.'
              : 'Scans you save while signed in appear here.'
          }
          action={
            term || verdict ? (
              <Button variant="secondary" onClick={() => { setSearch(''); setTerm(''); setVerdict(''); setPage(1) }}>
                Clear filters
              </Button>
            ) : (
              <Button as={Link} to="/app/scanner">Scan a link</Button>
            )
          }
        />
      ) : null}

      {scans.length ? (
        <>
          <div className="surface hidden overflow-hidden md:block">
            <table className="w-full text-left text-sm">
              <thead className="table-head">
                <tr>
                  <th className="px-4 py-3 font-medium">Target</th>
                  <th className="px-4 py-3 font-medium">Verdict</th>
                  <th className="px-4 py-3 font-medium">Risk</th>
                  <th className="px-4 py-3 font-medium">Findings</th>
                  <th className="px-4 py-3 font-medium">When</th>
                  <th className="px-4 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.07]">
                {scans.map((scan) => {
                  const tone = riskTone(scan.risk_band)
                  return (
                    <tr key={scan.id} className="hover:bg-white/[0.04]">
                      <td className="max-w-[280px] px-4 py-3">
                        <Link to={`/app/history/${scan.id}`} className="block">
                          <span className="block truncate font-medium text-slate-800">{scan.domain}</span>
                          <span className="block truncate font-mono text-xs text-slate-500">
                            {truncate(scan.target_url, 60)}
                          </span>
                        </Link>
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={tone.badge}>{tone.label}</Badge>
                        {scan.top_severity ? (
                          <div className="mt-1">
                            <Badge tone={SEVERITY_TONES[scan.top_severity] || 'neutral'}>
                              {scan.top_severity}
                            </Badge>
                          </div>
                        ) : null}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`text-sm font-semibold ${tone.text}`}>{scan.risk_score}</span>
                        <span className="text-xs text-slate-400">/100</span>
                      </td>
                      <td className="px-4 py-3 text-slate-600">{scan.finding_count}</td>
                      <td className="px-4 py-3 text-xs text-slate-500">{timeAgo(scan.created_at)}</td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1">
                          <Button as={Link} to={`/app/history/${scan.id}`} variant="ghost" size="sm">
                            View
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-red-700 hover:bg-red-50"
                            onClick={() => setDeleteTarget(scan)}
                            aria-label={`Delete scan of ${scan.domain}`}
                          >
                            <Trash2 className="h-4 w-4" aria-hidden="true" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <ul className="space-y-2 md:hidden">
            {scans.map((scan) => {
              const tone = riskTone(scan.risk_band)
              return (
                <li key={scan.id} className="surface p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-800">{scan.domain}</p>
                      <p className="truncate font-mono text-[11px] text-slate-500">{scan.target_url}</p>
                    </div>
                    <Badge tone={tone.badge}>{tone.label}</Badge>
                  </div>
                  <div className="mt-2 flex items-center gap-3 text-xs text-slate-500">
                    <span className={`font-semibold ${tone.text}`}>{scan.risk_score}/100</span>
                    <span>{scan.finding_count} findings</span>
                    <span>{timeAgo(scan.created_at)}</span>
                  </div>
                  <div className="mt-3 flex gap-2">
                    <Button as={Link} to={`/app/history/${scan.id}`} size="sm" variant="secondary" className="flex-1">
                      View report
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-red-700"
                      onClick={() => setDeleteTarget(scan)}
                      aria-label={`Delete scan of ${scan.domain}`}
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </Button>
                  </div>
                </li>
              )
            })}
          </ul>

          <Pagination
            page={page}
            pages={data?.pagination?.pages || 1}
            onChange={(next) => { setPage(next); window.scrollTo(0, 0) }}
          />
        </>
      ) : null}

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete this scan?"
        description={deleteTarget ? `The report for ${deleteTarget.domain} will be removed permanently.` : ''}
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={remove.isPending}>
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={remove.isPending}
              onClick={() => deleteTarget && remove.mutate(deleteTarget.id)}
            >
              Delete scan
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          This cannot be undone. Feedback tickets already attached to the scan are kept for support history.
        </p>
      </Modal>

      <Modal
        open={clearOpen}
        onClose={() => setClearOpen(false)}
        title="Clear your entire scan history?"
        footer={
          <>
            <Button variant="secondary" onClick={() => setClearOpen(false)} disabled={clearAll.isPending}>
              Cancel
            </Button>
            <Button variant="danger" loading={clearAll.isPending} onClick={() => clearAll.mutate()}>
              Clear all scans
            </Button>
          </>
        }
      >
        <p className="text-sm leading-6 text-slate-600">
          All saved scans and their reports will be permanently deleted from your account. Your learning progress and
          quiz history are not affected.
        </p>
      </Modal>
    </div>
  )
}
