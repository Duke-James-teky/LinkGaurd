import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bell, CheckCheck, Trash2 } from 'lucide-react'
import { api } from '../../lib/api'
import { timeAgo } from '../../lib/format'
import {
  Alert,
  Badge,
  Button,
  EmptyState,
  LoadingBlock,
  SectionHeading,
  Tabs,
} from '../../components/ui'
import { useToast } from '../../context/ToastContext'

const SEVERITY_TONE = {
  danger: 'danger',
  warning: 'warning',
  success: 'success',
  info: 'info',
}

export default function Notifications() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [view, setView] = useState('all')

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['notifications', 'list', page, view],
    queryFn: () =>
      api.get(`/notifications?page=${page}&page_size=20${view === 'unread' ? '&unread_only=true' : ''}`),
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['notifications'] })

  const markRead = useMutation({
    mutationFn: (id) => api.post(`/notifications/${id}/read`),
    onSuccess: invalidate,
  })

  const markAll = useMutation({
    mutationFn: () => api.post('/notifications/read-all'),
    onSuccess: (result) => {
      toast.success(result.message)
      invalidate()
    },
  })

  const remove = useMutation({
    mutationFn: (id) => api.delete(`/notifications/${id}`),
    onSuccess: invalidate,
    onError: (err) => toast.error(err.message),
  })

  const clearRead = useMutation({
    mutationFn: () => api.delete('/notifications'),
    onSuccess: (result) => {
      toast.success(result.message)
      invalidate()
    },
  })

  const items = data?.items || []
  const pageSize = data?.page_size || 20
  const pages = data ? Math.max(Math.ceil(data.total / pageSize), 1) : 1

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Notifications"
        title="Updates from LinkGuard"
        description="Security alerts, learning reminders and support replies."
        action={
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" size="sm" onClick={() => markAll.mutate()} loading={markAll.isPending}>
              <CheckCheck className="h-4 w-4" aria-hidden="true" />
              Mark all read
            </Button>
            <Button variant="ghost" size="sm" onClick={() => clearRead.mutate()} loading={clearRead.isPending}>
              Clear read
            </Button>
          </div>
        }
      />

      <div className="flex items-center justify-between gap-3">
        <Tabs
          items={[
            { value: 'all', label: 'All' },
            { value: 'unread', label: `Unread${data?.unread_count ? ` (${data.unread_count})` : ''}` },
          ]}
          value={view}
          onChange={(value) => { setView(value); setPage(1) }}
        />
        <Badge tone={data?.unread_count ? 'accent' : 'neutral'}>{data?.unread_count || 0} unread</Badge>
      </div>

      {isLoading ? <LoadingBlock label="Loading notifications…" rows={5} /> : null}
      {isError ? <Alert tone="danger" title="Notifications could not be loaded">{error?.message}</Alert> : null}

      {!isLoading && items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title={view === 'unread' ? 'Nothing unread' : 'No notifications yet'}
          description="Security alerts and support replies will appear here."
          action={view === 'unread' ? <Button variant="secondary" onClick={() => setView('all')}>View all</Button> : null}
        />
      ) : null}

      {items.length ? (
        <ul className="space-y-2">
          {items.map((item) => (
            <li
              key={item.id}
              className={`surface flex flex-col gap-2 p-4 sm:flex-row sm:items-start ${
                item.is_read ? '' : 'border-accent-400/25 bg-accent-400/[0.08]/30'
              }`}
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={SEVERITY_TONE[item.severity] || 'neutral'}>{item.severity}</Badge>
                  <span className="text-[11px] uppercase tracking-wide text-slate-500">
                    {item.type.replaceAll('_', ' ')}
                  </span>
                  <span className="text-xs text-slate-500">{timeAgo(item.created_at)}</span>
                  {!item.is_read ? <span className="h-2 w-2 rounded-full bg-accent-500" aria-label="Unread" /> : null}
                </div>
                <p className="mt-1.5 text-sm font-medium text-slate-100">{item.title}</p>
                <p className="mt-0.5 text-sm leading-6 text-slate-300">{item.body}</p>
                {item.link ? (
                  <Link
                    to={item.link}
                    onClick={() => { if (!item.is_read) markRead.mutate(item.id) }}
                    className="mt-1 inline-block text-xs font-medium text-accent-300 hover:text-accent-200"
                  >
                    Open related page
                  </Link>
                ) : null}
              </div>
              <div className="flex shrink-0 gap-1">
                {!item.is_read ? (
                  <Button variant="ghost" size="sm" onClick={() => markRead.mutate(item.id)}>
                    Mark read
                  </Button>
                ) : null}
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-red-700 hover:bg-red-50"
                  onClick={() => remove.mutate(item.id)}
                  aria-label="Delete notification"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </Button>
              </div>
            </li>
          ))}
        </ul>
      ) : null}

      {pages > 1 ? (
        <div className="flex items-center justify-between">
          <Button variant="secondary" size="sm" onClick={() => setPage((value) => Math.max(value - 1, 1))} disabled={page <= 1}>
            Previous
          </Button>
          <span className="text-sm text-slate-300">Page {page} of {pages}</span>
          <Button variant="secondary" size="sm" onClick={() => setPage((value) => Math.min(value + 1, pages))} disabled={page >= pages}>
            Next
          </Button>
        </div>
      ) : null}
    </div>
  )
}
