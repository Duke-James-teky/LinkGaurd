import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CreditCard, Search, ShieldCheck, XCircle } from 'lucide-react'
import { api } from '../../lib/api'
import { formatDateTime, formatNaira } from '../../lib/format'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  Input,
  LoadingBlock,
  Modal,
  Pagination,
  SectionHeading,
  Select,
  Textarea,
} from '../../components/ui'
import { useToast } from '../../context/ToastContext'

const STATUS_TONES = {
  initializing: 'info',
  pending: 'warning',
  activated: 'success',
  failed: 'danger',
  verification_failed: 'danger',
  awaiting_verification: 'warning',
  submitted: 'warning',
  verified: 'success',
  rejected: 'danger',
}

export default function AdminPayments() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [approveTarget, setApproveTarget] = useState(null)
  const [rejectTarget, setRejectTarget] = useState(null)
  const [note, setNote] = useState('')
  const [reason, setReason] = useState('')

  const params = new URLSearchParams({ page: String(page), page_size: '20' })
  if (status) params.set('status', status)
  if (term) params.set('search', term)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'payments', page, status, term],
    queryFn: () => api.get(`/admin/payments?${params.toString()}`),
    keepPreviousData: true,
  })

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['admin', 'payments'] })
    queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
  }

  const approve = useMutation({
    mutationFn: ({ id, value }) => api.post(`/admin/payments/${id}/approve`, { note: value || null }),
    onSuccess: () => {
      toast.success('Payment verified and subscription activated.')
      setApproveTarget(null)
      setNote('')
      refresh()
    },
    onError: (err) => toast.error(err.message || 'The payment could not be approved.'),
  })

  const reject = useMutation({
    mutationFn: ({ id, value }) => api.post(`/admin/payments/${id}/reject`, { reason: value }),
    onSuccess: () => {
      toast.success('Payment rejected and the user notified.')
      setRejectTarget(null)
      setReason('')
      refresh()
    },
    onError: (err) => toast.error(err.message || 'The payment could not be rejected.'),
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Payment activity"
        description="Paystack payments are verified automatically by the backend. Only historic manual OPay records can be approved or rejected here."
      />

      <Alert tone="info" title="Provider-controlled settlement">
        Paystack transactions cannot be manually approved or rejected. LinkGuard verifies the transaction with Paystack
        and reconciles the reference, amount, currency and customer before activating a subscription. Historic manual
        OPay submissions remain available for controlled review.
      </Alert>

      <form
        onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
        className="flex flex-col gap-2 sm:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search reference or payer name"
            aria-label="Search payments"
            className="pl-9"
          />
        </div>
        <Select
          value={status}
          onChange={(event) => { setStatus(event.target.value); setPage(1) }}
          aria-label="Filter by status"
          className="sm:w-44"
        >
          <option value="">All statuses</option>
          <option value="initializing">Initializing</option>
          <option value="pending">Pending Paystack confirmation</option>
          <option value="activated">Activated</option>
          <option value="failed">Failed</option>
          <option value="verification_failed">Verification mismatch</option>
          <option value="awaiting_verification">Legacy: awaiting review</option>
          <option value="verified">Legacy: verified</option>
          <option value="rejected">Legacy: rejected</option>
        </Select>
        <Button type="submit" variant="secondary">Search</Button>
      </form>

      {isLoading ? <LoadingBlock label="Loading payments…" rows={4} /> : null}
      {isError ? <Alert tone="danger" title="Payments could not be loaded">{error?.message}</Alert> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState
          icon={CreditCard}
          title="No payments match"
          description="Paystack checkouts and historic manual payment records will appear here."
        />
      ) : null}

      {data?.items?.length ? (
        <>
          <div className="space-y-2">
            {data.items.map((payment) => (
              <Card key={payment.id} className={['pending', 'awaiting_verification'].includes(payment.status) ? 'border-amber-200' : ''}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={STATUS_TONES[payment.status] || 'neutral'}>{payment.status.replaceAll('_', ' ')}</Badge>
                      <Badge tone="neutral">{payment.provider || 'legacy'}</Badge>
                      <span className="font-mono text-xs text-slate-500">{payment.reference}</span>
                    </div>
                    <p className="mt-1.5 text-sm font-medium text-slate-800">
                      {payment.plan_name} · {formatNaira(payment.amount_naira)}
                    </p>
                    <p className="mt-0.5 text-xs text-slate-600">
                      {payment.user_name || 'Deleted user'} {payment.user_email ? `· ${payment.user_email}` : ''}
                    </p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      Payer: {payment.payer_name || '—'} {payment.payer_bank ? `(${payment.payer_bank})` : ''} ·
                      Submitted {formatDateTime(payment.submitted_at)}
                    </p>
                    {payment.transaction_details ? (
                      <p className="mt-1 line-clamp-2 text-xs text-slate-500">{payment.transaction_details}</p>
                    ) : null}
                    {payment.rejection_reason ? (
                      <p className="mt-1 text-xs text-red-700">Rejected: {payment.rejection_reason}</p>
                    ) : null}
                    {payment.admin_note ? (
                      <p className="mt-1 text-xs text-slate-600">Note: {payment.admin_note}</p>
                    ) : null}
                  </div>
                  {payment.provider === 'opay_manual' && ['awaiting_verification', 'submitted', 'awaiting_payment'].includes(payment.status) ? (
                    <div className="flex shrink-0 gap-2">
                      <Button size="sm" onClick={() => { setApproveTarget(payment); setNote('') }}>
                        <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                        Verify
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        className="text-red-700"
                        onClick={() => { setRejectTarget(payment); setReason('') }}
                      >
                        <XCircle className="h-4 w-4" aria-hidden="true" />
                        Reject
                      </Button>
                    </div>
                  ) : null}
                </div>
              </Card>
            ))}
          </div>
          <Pagination page={page} pages={data.pagination?.pages || 1} onChange={setPage} />
        </>
      ) : null}

      <Modal
        open={Boolean(approveTarget)}
        onClose={() => setApproveTarget(null)}
        title="Approve this payment?"
        description={approveTarget ? `${approveTarget.plan_name} · ${formatNaira(approveTarget.amount_naira)}` : ''}
        footer={
          <>
            <Button variant="secondary" onClick={() => setApproveTarget(null)} disabled={approve.isPending}>
              Cancel
            </Button>
            <Button
              loading={approve.isPending}
              onClick={() => approve.mutate({ id: approveTarget.id, value: note })}
            >
              Verify and activate
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <Alert tone="warning">
            Confirm the transfer exists in OPay and that the amount matches exactly. This activates Premium for the
            user and sends them a notification.
          </Alert>
          <Field label="Administrator note" htmlFor="approve-note">
            <Textarea
              id="approve-note"
              value={note}
              onChange={(event) => setNote(event.target.value)}
              rows={2}
              maxLength={1000}
              placeholder="Optional internal note"
            />
          </Field>
        </div>
      </Modal>

      <Modal
        open={Boolean(rejectTarget)}
        onClose={() => setRejectTarget(null)}
        title="Reject this payment?"
        description={rejectTarget ? `${rejectTarget.plan_name} · ${formatNaira(rejectTarget.amount_naira)}` : ''}
        footer={
          <>
            <Button variant="secondary" onClick={() => setRejectTarget(null)} disabled={reject.isPending}>
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={reject.isPending}
              disabled={reason.trim().length < 5}
              onClick={() => reject.mutate({ id: rejectTarget.id, value: reason.trim() })}
            >
              Reject payment
            </Button>
          </>
        }
      >
        <Field label="Reason shown to the user" htmlFor="reject-reason" required>
          <Textarea
            id="reject-reason"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            rows={3}
            maxLength={1000}
            placeholder="For example: no matching transfer was found for this reference."
          />
        </Field>
      </Modal>
    </div>
  )
}
