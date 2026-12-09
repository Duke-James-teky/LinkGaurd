import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Download, MessageSquare, Paperclip, Send } from 'lucide-react'
import { api, apiBase } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  Field,
  Input,
  LoadingBlock,
  Textarea,
} from '../../components/ui'
import { formatDateTime } from '../../lib/format'
import { useToast } from '../../context/ToastContext'

const MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
const SUPPORTED_ATTACHMENT_TYPES = [
  'image/png', 'image/jpeg', 'image/webp', 'image/gif',
  'video/mp4', 'video/webm', 'video/quicktime',
  'audio/webm', 'audio/mpeg', 'audio/mp3', 'audio/ogg',
  'audio/wav', 'audio/x-wav', 'audio/mp4', 'audio/x-m4a',
  'application/pdf', 'text/plain',
].join(',')

const STATUS_TONES = {
  NEW: 'info',
  IN_REVIEW: 'warning',
  WAITING_FOR_USER: 'caution',
  RESOLVED: 'success',
  CLOSED: 'neutral',
}

export default function SupportTicket() {
  const { ticketId } = useParams()
  const toast = useToast()
  const queryClient = useQueryClient()
  const [reply, setReply] = useState('')
  const [file, setFile] = useState(null)

  const { data: ticket, isLoading, isError, error } = useQuery({
    queryKey: ['feedback', 'ticket', ticketId],
    queryFn: () => api.get(`/feedback/${ticketId}`),
    enabled: Boolean(ticketId),
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['feedback'] })

  const sendReply = useMutation({
    mutationFn: (message) => api.post(`/feedback/${ticketId}/messages`, { message }),
    onSuccess: () => {
      setReply('')
      toast.success('Reply sent.')
      invalidate()
    },
    onError: (err) => toast.error(err.message || 'The reply could not be sent.'),
  })

  const upload = useMutation({
    mutationFn: (uploadFile) => {
      const form = new FormData()
      form.append('file', uploadFile)
      return api.upload(`/feedback/${ticketId}/attachments`, form)
    },
    onSuccess: () => {
      setFile(null)
      toast.success('Attachment uploaded.')
      invalidate()
    },
    onError: (err) => toast.error(err.message || 'The attachment could not be uploaded.'),
  })

  const submitReply = (event) => {
    event.preventDefault()
    if (!reply.trim()) return
    sendReply.mutate(reply.trim())
  }

  if (isLoading) return <LoadingBlock label="Loading ticket…" rows={5} />

  if (isError || !ticket) {
    return (
      <div className="space-y-3">
        <Alert tone="danger" title="Ticket unavailable">
          {error?.message || 'This ticket may have been closed or belongs to another account.'}
        </Alert>
        <Button as={Link} to="/app/profile/support" variant="secondary">Back to support</Button>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Link
        to="/app/profile/support"
        className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-800"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        All tickets
      </Link>

      <Card>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={STATUS_TONES[ticket.status] || 'neutral'}>{ticket.status.replaceAll('_', ' ')}</Badge>
          <span className="font-mono text-xs text-slate-500">{ticket.ticket_number}</span>
          <Badge tone="neutral">{ticket.category_label}</Badge>
          <span className="ml-auto text-xs text-slate-400">Updated {formatDateTime(ticket.updated_at)}</span>
        </div>
        <h1 className="mt-2 text-xl font-semibold text-slate-800">{ticket.subject}</h1>
        <p className="mt-1 text-sm leading-6 text-slate-700">{ticket.message}</p>
        {ticket.related_scan_id ? (
          <Link
            to={`/app/history/${ticket.related_scan_id}`}
            className="mt-2 inline-flex text-xs font-medium text-accent-700 hover:text-accent-800"
          >
            View the related scan{ticket.related_url ? ` (${ticket.related_url})` : ''}
          </Link>
        ) : null}
      </Card>

      <div className="space-y-3">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <MessageSquare className="h-4 w-4 text-accent-700" aria-hidden="true" />
          Conversation
        </h2>
        {(ticket.messages || []).length === 0 ? (
          <p className="text-sm text-slate-500">No replies yet.</p>
        ) : (
          <ul className="space-y-3">
            {ticket.messages.map((item) => (
              <li
                key={item.id}
                className={`rounded-xl border p-4 ${
                  item.is_staff ? 'border-accent-200 bg-accent-50/50' : 'border-line bg-white/[0.045]'
                }`}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-sm font-medium text-slate-800">{item.author_name}</p>
                  {item.is_staff ? <Badge tone="accent">LinkGuard support</Badge> : null}
                  <span className="ml-auto text-xs text-slate-500">{formatDateTime(item.created_at)}</span>
                </div>
                <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-700">{item.body}</p>
                {item.attachments?.length ? (
                  <ul className="mt-2 space-y-1">
                    {item.attachments.map((attachment) => (
                      <li key={attachment.id}>
                        <a
                          href={`${apiBase()}/feedback/attachments/${attachment.id}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 text-xs font-medium text-accent-700 hover:text-accent-800"
                        >
                          <Download className="h-3.5 w-3.5" aria-hidden="true" />
                          {attachment.original_name}
                        </a>
                      </li>
                    ))}
                  </ul>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>

      {ticket.status !== 'CLOSED' ? (
        <Card>
          <form onSubmit={submitReply}>
            <Field label="Reply to this ticket" htmlFor="ticket-reply">
              <Textarea
                id="ticket-reply"
                value={reply}
                onChange={(event) => setReply(event.target.value)}
                rows={3}
                maxLength={4000}
                placeholder="Add more detail or answer a question from support."
              />
            </Field>
            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit" size="sm" loading={sendReply.isPending} disabled={!reply.trim()}>
                <Send className="h-4 w-4" aria-hidden="true" />
                Send reply
              </Button>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-edge bg-white/[0.045] px-3 py-2 text-sm font-medium text-slate-700 hover:bg-white/[0.04]">
                <Paperclip className="h-4 w-4" aria-hidden="true" />
                {file ? 'Choose another file' : 'Attach a file'}
                <input
                  type="file"
                  className="sr-only"
                  accept={SUPPORTED_ATTACHMENT_TYPES}
                  disabled={upload.isPending}
                  onChange={(event) => {
                    const selected = event.target.files?.[0]
                    if (!selected) return
                    if (selected.size > MAX_ATTACHMENT_BYTES) {
                      toast.error('Attachments must be 5 MB or smaller.')
                      event.target.value = ''
                      return
                    }
                    setFile(selected)
                    upload.mutate(selected)
                    event.target.value = ''
                  }}
                />
              </label>
              {upload.isPending ? <span className="text-xs text-slate-500">Uploading…</span> : null}
              {file && !upload.isPending ? (
                <span className="max-w-[180px] truncate text-xs text-slate-500">{file.name}</span>
              ) : null}
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Images, videos, audio, PDFs and plain text are private to you and support staff. Maximum size 5 MB.
            </p>
          </form>
        </Card>
      ) : (
        <Alert tone="neutral">This ticket is closed. Open a new ticket if you need more help.</Alert>
      )}
    </div>
  )
}
