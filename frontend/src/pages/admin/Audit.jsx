import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ScrollText, Search } from 'lucide-react'
import { api } from '../../lib/api'
import { formatDateTime } from '../../lib/format'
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
} from '../../components/ui'

export default function AdminAudit() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [action, setAction] = useState('')
  const [selected, setSelected] = useState(null)

  const params = new URLSearchParams({ page: String(page), page_size: '30' })
  if (term) params.set('search', term)
  if (action.trim()) params.set('action', action.trim())

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'audit', page, term, action],
    queryFn: () => api.get(`/admin/audit-logs?${params.toString()}`),
    keepPreviousData: true,
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Audit logs"
        description="Privileged actions recorded by the platform. Entries are append-only."
      />

      <form
        onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
        className="flex flex-col gap-2 sm:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search actor, entity or action"
            aria-label="Search audit logs"
            className="pl-9"
          />
        </div>
        <Input
          value={action}
          onChange={(event) => setAction(event.target.value)}
          placeholder="Filter by action (e.g. payment.approve)"
          aria-label="Filter by action"
          className="sm:w-64"
        />
        <Button type="submit" variant="secondary">Apply</Button>
      </form>

      {isLoading ? <LoadingBlock label="Loading audit logs…" rows={5} /> : null}
      {isError ? <Alert tone="danger" title="Audit logs could not be loaded">{error?.message}</Alert> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState icon={ScrollText} title="No audit entries match" description="Adjust the filters and try again." />
      ) : null}

      {data?.items?.length ? (
        <>
          <div className="surface overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="table-head">
                <tr>
                  <th className="px-4 py-3 font-medium">When</th>
                  <th className="px-4 py-3 font-medium">Actor</th>
                  <th className="px-4 py-3 font-medium">Action</th>
                  <th className="px-4 py-3 font-medium">Entity</th>
                  <th className="px-4 py-3 text-right font-medium">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.07]">
                {data.items.map((entry) => (
                  <tr key={entry.id} className="hover:bg-white/[0.04]">
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-500">
                      {formatDateTime(entry.created_at)}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{entry.actor_email || 'system'}</td>
                    <td className="px-4 py-3">
                      <Badge tone="neutral">{entry.action}</Badge>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      {entry.entity_type ? `${entry.entity_type}${entry.entity_id ? ` · ${entry.entity_id}` : ''}` : '—'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setSelected(entry)}
                        disabled={!entry.meta || Object.keys(entry.meta).length === 0}
                      >
                        View
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={page} pages={data.pagination?.pages || 1} onChange={setPage} />
        </>
      ) : null}

      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title="Audit entry details"
        description={selected ? `${selected.action} · ${formatDateTime(selected.created_at)}` : ''}
        footer={<Button onClick={() => setSelected(null)}>Close</Button>}
      >
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between gap-4">
            <dt className="text-slate-500">Actor</dt>
            <dd className="text-slate-800">{selected?.actor_email || 'system'}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-slate-500">Entity</dt>
            <dd className="text-right text-slate-800">
              {selected?.entity_type || '—'} {selected?.entity_id ? `(${selected.entity_id})` : ''}
            </dd>
          </div>
        </dl>
        <pre className="mt-3 max-h-64 overflow-auto rounded-xl border border-line bg-ink-950/70 p-3 text-[11px] leading-5 text-slate-300">
          {JSON.stringify(selected?.meta || {}, null, 2)}
        </pre>
      </Modal>
    </div>
  )
}
