import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bell, CheckCheck } from 'lucide-react'
import { api } from '../lib/api'
import { timeAgo } from '../lib/format'
import { Badge, IconButton } from './ui'

const SEVERITY_DOT = {
  danger: 'bg-red-500',
  warning: 'bg-amber-500',
  success: 'bg-emerald-500',
  info: 'bg-sky-500',
}

export default function NotificationBell() {
  const [open, setOpen] = useState(false)
  const containerRef = useRef(null)
  const queryClient = useQueryClient()

  const { data } = useQuery({
    queryKey: ['notifications', 'bell'],
    queryFn: () => api.get('/notifications?page_size=6'),
    refetchInterval: 60_000,
  })

  const markRead = useMutation({
    mutationFn: (id) => api.post(`/notifications/${id}/read`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] })
    },
  })

  const markAll = useMutation({
    mutationFn: () => api.post('/notifications/read-all'),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  useEffect(() => {
    if (!open) return undefined
    const onClick = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) setOpen(false)
    }
    const onKey = (event) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const unread = data?.unread_count || 0
  const items = data?.items || []

  return (
    <div className="relative" ref={containerRef}>
      <IconButton
        label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-haspopup="dialog"
        className="relative"
      >
        <Bell className="h-5 w-5" aria-hidden="true" />
        {unread > 0 ? (
          <span className="absolute right-1.5 top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-semibold leading-none text-white">
            {unread > 9 ? '9+' : unread}
          </span>
        ) : null}
      </IconButton>

      {open ? (
        <div
          role="dialog"
          aria-label="Notifications"
          className="absolute right-0 z-50 mt-2 w-[calc(100vw-2rem)] max-w-sm animate-fade-in overflow-hidden rounded-xl border border-line bg-ink-900/95 shadow-panel backdrop-blur-xl"
        >
          <div className="flex items-center justify-between border-b border-white/[0.07] px-4 py-3">
            <p className="text-sm font-semibold text-slate-800">Notifications</p>
            {unread > 0 ? (
              <button
                type="button"
                onClick={() => markAll.mutate()}
                className="inline-flex items-center gap-1 text-xs font-medium text-accent-300 transition-colors hover:text-accent-200"
              >
                <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                Mark all read
              </button>
            ) : null}
          </div>

          <div className="max-h-80 overflow-y-auto">
            {items.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-slate-500">You have no notifications yet.</p>
            ) : (
              <ul className="divide-y divide-white/[0.07]">
                {items.map((item) => (
                  <li key={item.id} className={item.is_read ? '' : 'bg-accent-400/[0.06]'}>
                    <Link
                      to={item.link || '/app/notifications'}
                      onClick={() => {
                        if (!item.is_read) markRead.mutate(item.id)
                        setOpen(false)
                      }}
                      className="flex gap-3 px-4 py-3 transition-colors hover:bg-white/[0.04]"
                    >
                      <span
                        className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                          SEVERITY_DOT[item.severity] || SEVERITY_DOT.info
                        }`}
                        aria-hidden="true"
                      />
                      <span className="min-w-0 flex-1">
                        <span className="block text-sm font-medium text-slate-800">{item.title}</span>
                        <span className="mt-0.5 line-clamp-2 block text-xs text-slate-600">{item.body}</span>
                        <span className="mt-1 block text-[11px] text-slate-400">{timeAgo(item.created_at)}</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="flex items-center justify-between border-t border-white/[0.07] px-4 py-2.5">
            <Badge tone={unread ? 'accent' : 'neutral'}>{unread} unread</Badge>
            <Link
              to="/app/notifications"
              onClick={() => setOpen(false)}
              className="text-xs font-medium text-accent-300 transition-colors hover:text-accent-200"
            >
              View all
            </Link>
          </div>
        </div>
      ) : null}
    </div>
  )
}
