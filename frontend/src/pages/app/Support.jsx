import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { LifeBuoy, MessageCircle, Plus } from 'lucide-react'
import { api } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  Input,
  LoadingBlock,
  SectionHeading,
  Select,
  Textarea,
} from '../../components/ui'
import { FEEDBACK_CATEGORIES } from '../../lib/constants'
import { formatDateTime } from '../../lib/format'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { useToast } from '../../context/ToastContext'

const STATUS_TONES = {
  NEW: 'info',
  IN_REVIEW: 'warning',
  WAITING_FOR_USER: 'caution',
  RESOLVED: 'success',
  CLOSED: 'neutral',
}

export default function Support() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const toast = useToast()
  const queryClient = useQueryClient()
  const { config } = useConfig()
  const scanId = params.get('scan') || ''
  const [openForm, setOpenForm] = useState(Boolean(scanId))
  const [category, setCategory] = useState(scanId ? 'false_positive' : 'general_feedback')
  const [subject, setSubject] = useState(scanId ? 'Feedback on a saved scan' : '')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const { data, isLoading, isError, error: loadError } = useQuery({
    queryKey: ['feedback', 'tickets', 1],
    queryFn: () => api.get('/feedback?page_size=20'),
  })

  const create = useMutation({
    mutationFn: (payload) => api.post('/feedback', payload),
    onSuccess: (ticket) => {
      toast.success(`Ticket ${ticket.ticket_number} created.`)
      queryClient.invalidateQueries({ queryKey: ['feedback'] })
      navigate(`/app/profile/support/${ticket.id}`)
    },
    onError: (err) => setError(err.message || 'The ticket could not be created.'),
  })

  const submit = (event) => {
    event.preventDefault()
    setError('')
    if (subject.trim().length < 4) {
      setError('Give the ticket a short subject.')
      return
    }
    if (message.trim().length < 10) {
      setError('Describe the issue in at least 10 characters.')
      return
    }
    create.mutate({
      category,
      subject: subject.trim(),
      message: message.trim(),
      scan_id: scanId || null,
    })
  }

  const supportHref = whatsappLink(config, 'Hello LinkGuard, I need help with a support ticket.')

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Support"
        title="Get help or send feedback"
        description="Every ticket has a reference and a reply thread. For urgent payment questions, WhatsApp is fastest."
        action={
          <Button size="sm" onClick={() => setOpenForm((value) => !value)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New ticket
          </Button>
        }
      />

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {openForm ? (
            <Card className="border-accent-200">
              <h2 className="text-sm font-semibold text-slate-800">Open a support ticket</h2>
              {scanId ? (
                <p className="mt-1 text-xs text-slate-500">
                  This ticket will be linked to the scan you selected.
                </p>
              ) : null}
              {error ? <Alert tone="danger" className="mt-3">{error}</Alert> : null}
              <form onSubmit={submit} className="mt-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field label="Category" htmlFor="ticket-category">
                    <Select id="ticket-category" value={category} onChange={(event) => setCategory(event.target.value)}>
                      {FEEDBACK_CATEGORIES.map((item) => (
                        <option key={item.value} value={item.value}>{item.label}</option>
                      ))}
                    </Select>
                  </Field>
                  <Field label="Subject" htmlFor="ticket-subject" required>
                    <Input
                      id="ticket-subject"
                      value={subject}
                      onChange={(event) => setSubject(event.target.value)}
                      maxLength={200}
                      required
                    />
                  </Field>
                </div>
                <Field
                  label="What happened?"
                  htmlFor="ticket-message"
                  hint="Include the link or scan reference if relevant. Never include passwords or OTPs."
                  required
                >
                  <Textarea
                    id="ticket-message"
                    value={message}
                    onChange={(event) => setMessage(event.target.value)}
                    maxLength={4000}
                    rows={5}
                    required
                  />
                </Field>
                <div className="flex flex-wrap gap-2">
                  <Button type="submit" loading={create.isPending}>Submit ticket</Button>
                  <Button type="button" variant="ghost" onClick={() => setOpenForm(false)}>Cancel</Button>
                </div>
              </form>
            </Card>
          ) : null}

          <div>
            <h2 className="text-sm font-semibold text-slate-800">Your tickets</h2>
            {isLoading ? <LoadingBlock label="Loading tickets…" rows={3} className="mt-2" /> : null}
            {isError ? <Alert tone="danger" className="mt-2">{loadError?.message}</Alert> : null}
            {!isLoading && data?.items?.length === 0 ? (
              <EmptyState
                icon={LifeBuoy}
                title="No support tickets yet"
                description="If a scan looks wrong, or something is not working, open a ticket and we can track it."
                action={<Button size="sm" onClick={() => setOpenForm(true)}>Open your first ticket</Button>}
                className="mt-2"
              />
            ) : null}
            <ul className="mt-2 space-y-2">
              {(data?.items || []).map((ticket) => (
                <li key={ticket.id}>
                  <Link
                    to={`/app/profile/support/${ticket.id}`}
                    className="block rounded-xl border border-edge bg-white/[0.045] p-4 transition hover:border-accent-300"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={STATUS_TONES[ticket.status] || 'neutral'}>
                        {ticket.status.replaceAll('_', ' ')}
                      </Badge>
                      <span className="font-mono text-xs text-slate-500">{ticket.ticket_number}</span>
                      <span className="text-xs text-slate-500">{ticket.category_label}</span>
                      <span className="ml-auto text-xs text-slate-400">{formatDateTime(ticket.updated_at)}</span>
                    </div>
                    <p className="mt-1.5 text-sm font-medium text-slate-800">{ticket.subject}</p>
                    <p className="mt-0.5 line-clamp-2 text-xs leading-5 text-slate-600">{ticket.message}</p>
                    <p className="mt-1 text-xs text-slate-500">{ticket.reply_count} replies</p>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <Card className="h-fit">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <MessageCircle className="h-4 w-4 text-emerald-700" aria-hidden="true" />
            WhatsApp support
          </h2>
          <p className="mt-1 text-xs leading-5 text-slate-600">
            Use WhatsApp for payment verification follow-ups or if you cannot sign in.
          </p>
          {supportHref ? (
            <Button
              as="a"
              href={supportHref}
              target="_blank"
              rel="noopener noreferrer"
              variant="secondary"
              size="sm"
              className="mt-3 w-full"
            >
              Chat with support
            </Button>
          ) : (
            <p className="mt-2 text-xs text-slate-500">Support contact is not configured on this deployment.</p>
          )}
          <p className="mt-3 text-[11px] leading-5 text-slate-500">
            LinkGuard staff will never ask for your password, bank PIN, OTP or full card details.
          </p>
        </Card>
      </div>
    </div>
  )
}
