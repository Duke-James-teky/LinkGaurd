import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { CheckCircle2, Clock, MessageCircle, RefreshCw, XCircle } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { formatDateTime, formatNaira } from '../../lib/format'

const STATUS = {
  PENDING: {
    tone: 'warning',
    icon: Clock,
    title: 'Awaiting administrator verification',
    body: 'Your reference has been received. An administrator will match it to the transfer before activating Premium.',
  },
  VERIFIED: {
    tone: 'success',
    icon: CheckCircle2,
    title: 'Payment verified',
    body: 'Your payment has been confirmed and Premium has been activated on your account.',
  },
  REJECTED: {
    tone: 'danger',
    icon: XCircle,
    title: 'Payment could not be verified',
    body: 'The reference did not match a transfer. Check the reference and submit again, or contact support.',
  },
}

export default function PaymentPending() {
  const [params] = useSearchParams()
  const paymentId = params.get('payment')
  const { config } = useConfig()

  const { data: payments, isLoading, refetch, isFetching } = useQuery({
    queryKey: ['subscriptions', 'payments'],
    queryFn: () => api.get('/subscriptions/payments?page_size=10'),
  })

  const payment = payments?.items?.find((item) => item.id === paymentId) || payments?.items?.[0]

  if (isLoading) return <LoadingBlock label="Loading payment status…" rows={3} />

  const status = payment ? STATUS[payment.status] || STATUS.PENDING : null
  const StatusIcon = status?.icon || Clock
  const supportHref = whatsappLink(
    config,
    payment
      ? `Hello LinkGuard, I need help with my payment (reference: ${payment.reference}, plan: ${payment.plan_name}).`
      : 'Hello LinkGuard, I need help with my Premium payment.',
  )

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <SectionHeading
        eyebrow="Premium"
        title="Payment status"
        description="Premium activates only after an administrator verifies the transfer."
        action={
          <Button size="sm" variant="secondary" onClick={() => refetch()} loading={isFetching}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      {!payment ? (
        <Card>
          <p className="text-sm text-slate-600">No payment submission was found on this account.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button as={Link} to="/app/premium/checkout" size="sm">Submit a payment</Button>
            <Button as={Link} to="/app/premium" size="sm" variant="secondary">View plans</Button>
          </div>
        </Card>
      ) : (
        <>
          <Card className={status.tone === 'success' ? 'border-emerald-200' : status.tone === 'danger' ? 'border-danger' : 'border-amber-200'}>
            <div className="flex items-start gap-3">
              <span
                className={`inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full ${
                  status.tone === 'success'
                    ? 'bg-emerald-50 text-emerald-700'
                    : status.tone === 'danger'
                      ? 'bg-red-50 text-red-700'
                      : 'bg-amber-50 text-amber-700'
                }`}
              >
                <StatusIcon className="h-5 w-5" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold text-slate-800">{status.title}</h2>
                  <Badge tone={status.tone}>{payment.status}</Badge>
                </div>
                <p className="mt-1 text-sm leading-6 text-slate-600">{status.body}</p>
                {payment.rejection_reason ? (
                  <p className="mt-2 rounded-lg bg-red-50 p-2 text-xs text-red-800">{payment.rejection_reason}</p>
                ) : null}
                {payment.admin_note ? (
                  <p className="mt-2 text-xs text-slate-600">Administrator note: {payment.admin_note}</p>
                ) : null}
              </div>
            </div>

            <dl className="mt-4 grid gap-3 border-t border-line pt-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-slate-500">Plan</dt>
                <dd className="mt-0.5 font-medium text-slate-800">{payment.plan_name}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Amount</dt>
                <dd className="mt-0.5 font-medium text-slate-800">{formatNaira(payment.amount_naira)}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Reference</dt>
                <dd className="mt-0.5 break-all font-mono text-xs text-slate-800">{payment.reference}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Submitted</dt>
                <dd className="mt-0.5 font-medium text-slate-800">{formatDateTime(payment.submitted_at)}</dd>
              </div>
              {payment.verified_at ? (
                <div>
                  <dt className="text-xs text-slate-500">Verified</dt>
                  <dd className="mt-0.5 font-medium text-slate-800">{formatDateTime(payment.verified_at)}</dd>
                </div>
              ) : null}
            </dl>
          </Card>

          <Alert tone="info">
            Keep your transaction receipt until verification completes. If you submitted the wrong reference, open a
            support ticket with the correct one — do not send a second payment without checking first.
          </Alert>

          <div className="flex flex-wrap gap-2">
            <Button as={Link} to="/app/premium" size="sm" variant="secondary">Premium plans</Button>
            {supportHref ? (
              <Button as="a" href={supportHref} target="_blank" rel="noopener noreferrer" size="sm">
                <MessageCircle className="h-4 w-4" aria-hidden="true" />
                Contact support
              </Button>
            ) : null}
            {payment.status === 'REJECTED' ? (
              <Button as={Link} to="/app/premium/checkout" size="sm" variant="secondary">
                Submit a correction
              </Button>
            ) : null}
          </div>
        </>
      )}
    </div>
  )
}
