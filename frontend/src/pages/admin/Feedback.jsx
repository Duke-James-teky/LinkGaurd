import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Inbox, Send } from 'lucide-react'
import { api } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingBlock,
  SectionHeading,
  Select,
  Textarea,
} from '../../components/ui'
import { FEEDBACK_CATEGORIES, TICKET_STATUSES } from '../../lib/constants'
import { formatDateTime } from '../../lib/format'
import { useToast } from '../../context/ToastContext'

const STATUS_TONES = {
  NEW: 'info',
  IN_REVIEW: 'warning',
  WAITING_FOR_USER: 'caution',
  RESOLVED: 'success',
  CLOSED: 'neutral',
}

const PRIORITIES = ['low', 'normal', 'high', 'urgent']

export default function AdminFeedback() {
  const { ticketId } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const queryClient = useQueryClient()
  const [status, setStatus] = useState('')
  const [category, setCategory] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [reply, setReply] = useState('')

  const params = new URLSearchParams({ page_size: '30' })
  if (status) params.set('status', status)
  if (category) params.set('category', category)
  if (term) params.set('search', term)

  const { data: inbox, isLoading } = useQuery({
    queryKey: ['admin', 'feedback', status, category, term],
    queryFn: () => api.get(`/admin/feedback?${params.toString()}`),
  })

  const { data: ticket, isLoading: ticketLoading } = useQuery({
    queryKey: ['admin', 'feedback', 'ticket', ticketId],
    queryFn: () => api.get(`/admin/feedback/${ticketId}`),
    enabled: Boolean(ticketId),
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['admin', 'feedback'] })

  const update = useMutation({
    mutationFn: (payload) => api.patch(`/admin/feedback/${ticketId}`, payload),
    onSuccess: () => {
      toast.success('Ticket updated.')
      invalidate()
    },
    onError: (err) => toast.error(err.message || 'The ticket could not be updated.'),
  })

  const sendReply = useMutation({
    mutationFn: (message) => api.post(`/admin/feedback/${ticketId}/messages`, { message }),
    onSuccess: () => {
      setReply('')
      toast.success('Reply sent to the user.')
      invalidate()
    },
    onError: (err) => toast.error(err.message || 'The reply could not be sent.'),
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Feedback inbox"
        description="Review user reports, reply and track status. Replying marks the ticket as waiting for the user."
      />

      <div className="grid gap-4 lg:grid-cols-[340px_1fr]">
        <div className="space-y-3">
          <form
            onSubmit={(event) => { event.preventDefault(); setTerm(search.trim()) }}
            className="space-y-2"
          >
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search subject, message or ticket"
              aria-label="Search tickets"
            />
            <div className="flex gap-2">
              <Select value={status} onChange={(event) => setStatus(event.target.value)} aria-label="Filter status">
                <option value="">All statuses</option>
                {TICKET_STATUSES.map((value) => (
                  <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>
                ))}
              </Select>
              <Select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter category">
                <option value="">All categories</option>
                {FEEDBACK_CATEGORIES.map((item) => (
                  <option key={item.value} value={item.value}>{item.label}</option>
                ))}
              </Select>
            </div>
            <Button type="submit" variant="secondary" size="sm" className="w-full">Apply filters</Button>
          </form>

          {isLoading ? <LoadingBlock label="Loading inbox…" rows={3} /> : null}
          {!isLoading && inbox?.items?.length === 0 ? (
            <EmptyState icon={Inbox} title="Inbox empty" description="No tickets match these filters." />
          ) : null}

          <ul className="space-y-2">
            {(inbox?.items || []).map((item) => (
              <li key={item.id}>
                <Link
                  to={`/admin/feedback/${item.id}`}
                  className={`block rounded-xl border bg-white/[0.045] p-3.5 transition ${
                    item.id === ticketId ? 'border-accent-400 ring-1 ring-accent-200' : 'border-edge hover:border-accent-300'
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone={STATUS_TONES[item.status] || 'neutral'}>{item.status.replaceAll('_', ' ')}</Badge>
                    <Badge tone={item.priority === 'urgent' ? 'danger' : item.priority === 'high' ? 'warning' : 'neutral'}>
                      {item.priority}
                    </Badge>
                    <span className="font-mono text-[11px] text-slate-500">{item.ticket_number}</span>
                  </div>
                  <p className="mt-1 text-sm font-medium leading-5 text-slate-800">{item.subject}</p>
                  <p className="mt-0.5 line-clamp-2 text-xs text-slate-500">{item.message}</p>
                  <p className="mt-1 text-[11px] text-slate-400">{formatDateTime(item.updated_at)}</p>
                </Link>
              </li>
            ))}
          </ul>
        </div>

        <div>
          {!ticketId ? (
            <Card className="flex h-full min-h-[280px] flex-col items-center justify-center text-center">
              <Inbox className="h-8 w-8 text-slate-300" aria-hidden="true" />
              <p className="mt-3 text-sm font-medium text-slate-800">Select a ticket</p>
              <p className="mt-1 max-w-xs text-xs text-slate-500">
                Choose a ticket from the inbox to read the full conversation and reply.
              </p>
            </Card>
          ) : ticketLoading ? (
            <LoadingBlock label="Loading ticket…" rows={4} />
          ) : !ticket ? (
            <Alert tone="danger">This ticket could not be loaded.</Alert>
          ) : (
            <div className="space-y-3">
              <Card>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={STATUS_TONES[ticket.status] || 'neutral'}>{ticket.status.replaceAll('_', ' ')}</Badge>
                  <Badge tone="neutral">{ticket.category_label}</Badge>
                  <span className="font-mono text-xs text-slate-500">{ticket.ticket_number}</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="ml-auto"
                    onClick={() => navigate('/admin/feedback')}
                  >
                    <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                    Close panel
                  </Button>
                </div>
                <h2 className="mt-2 text-base font-semibold text-slate-800">{ticket.subject}</h2>
                <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-slate-700">{ticket.message}</p>
                {ticket.related_scan_id ? (
                  <p className="mt-2 text-xs text-slate-500">
                    Related scan: <span className="font-mono">{ticket.related_scan_id}</span>
                    {ticket.related_url ? ` · ${ticket.related_url}` : ''}
                  </p>
                ) : null}
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  <div>
                    <label htmlFor="ticket-status" className="mb-1 block text-xs font-medium text-slate-600">Status</label>
                    <Select
                      id="ticket-status"
                      value={ticket.status}
                      onChange={(event) => update.mutate({ status: event.target.value })}
                    >
                      {TICKET_STATUSES.map((value) => (
                        <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <label htmlFor="ticket-priority" className="mb-1 block text-xs font-medium text-slate-600">Priority</label>
                    <Select
                      id="ticket-priority"
                      value={ticket.priority}
                      onChange={(event) => update.mutate({ priority: event.target.value })}
                    >
                      {PRIORITIES.map((value) => (
                        <option key={value} value={value}>{value}</option>
                      ))}
                    </Select>
                  </div>
                </div>
              </Card>

              <Card>
                <h3 className="text-sm font-semibold text-slate-800">Conversation</h3>
                <ul className="mt-2 space-y-3">
                  {(ticket.messages || []).map((item) => (
                    <li
                      key={item.id}
                      className={`rounded-xl border p-3 ${item.is_staff ? 'border-accent-200 bg-accent-50/50' : 'border-edge'}`}
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="text-sm font-medium text-slate-800">{item.author_name}</p>
                        {item.is_staff ? <Badge tone="accent">Staff</Badge> : null}
                        <span className="ml-auto text-xs text-slate-400">{formatDateTime(item.created_at)}</span>
                      </div>
                      <p className="mt-1.5 whitespace-pre-wrap text-sm leading-6 text-slate-700">{item.body}</p>
                      {item.attachments?.length ? (
                        <ul className="mt-2 space-y-1 text-xs">
                          {item.attachments.map((attachment) => (
                            <li key={attachment.id}>
                              <a
                                href={`/api/v1/feedback/attachments/${attachment.id}`}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="font-medium text-accent-700 underline"
                              >
                                {attachment.original_name}
                              </a>
                            </li>
                          ))}
                        </ul>
                      ) : null}
                    </li>
                  ))}
                </ul>
              </Card>

              <Card>
                <form
                  onSubmit={(event) => {
                    event.preventDefault()
                    if (reply.trim()) sendReply.mutate(reply.trim())
                  }}
                >
                  <label htmlFor="admin-reply" className="mb-1 block text-sm font-medium text-slate-700">
                    Reply to the user
                  </label>
                  <Textarea
                    id="admin-reply"
                    value={reply}
                    onChange={(event) => setReply(event.target.value)}
                    rows={3}
                    maxLength={4000}
                    placeholder="Explain what you found, or ask for the detail you need."
                  />
                  <Button type="submit" size="sm" className="mt-2" loading={sendReply.isPending} disabled={!reply.trim()}>
                    <Send className="h-4 w-4" aria-hidden="true" />
                    Send reply
                  </Button>
                </form>
              </Card>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
