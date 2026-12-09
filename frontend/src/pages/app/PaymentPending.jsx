import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { CheckCircle2, Clock3, MessageCircle, RefreshCw, XCircle } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { formatDateTime, formatNaira } from '../../lib/format'

const STATUS = {
  awaiting_payment: {
    tone: 'warning',
    icon: Clock3,
    title: 'Payment awaiting confirmation',
    body: 'Paystack has not yet confirmed this payment. Refresh the status in a moment.',
  },
  activated: {
    tone: 'success',
    icon: CheckCircle2,
    title: 'Payment verified',
    body: 'Paystack confirmed your payment and LinkGuard has activated Premium.',
  },
  failed: {
    tone: 'danger',
    icon: XCircle,
    title: 'Payment was not completed',
    body: 'The payment could not be confirmed. You have not been granted Premium for this transaction.',
  },
}

export default function PaymentPending() {
  const [params] = useSearchParams()
  const reference = params.get('reference') || params.get('trxref') || ''
  const { config } = useConfig()

  const verification = useQuery({
    queryKey: ['subscriptions', 'payment-verification', reference],
    queryFn: () => api.get(`/subscriptions/payments/verify?reference=${encodeURIComponent(reference)}`),
    enabled: Boolean(reference),
    retry: false,
  })

  const history = useQuery({
    queryKey: ['subscriptions', 'payments'],
    queryFn: () => api.get('/subscriptions/payments?page_size=10'),
    enabled: !reference,
  })

  const payment = reference ? verification.data : history.data?.items?.[0]
  const status = payment ? STATUS[payment.status] : null
  const StatusIcon = status?.icon || Clock3
  const isWaiting = payment?.status === 'awaiting_payment'
  const supportHref = whatsappLink(
    config,
    payment
      ? `Hello LinkGuard, I need help with Paystack payment ${payment.reference} for ${payment.plan_name}.`
      : 'Hello LinkGuard, I need help with my Premium payment.',
  )

  if (reference && verification.isLoading) {
    return <LoadingBlock label="Verifying your payment with Paystack…" rows={3} />
  }
  if (!reference && history.isLoading) {
    return <LoadingBlock label="Loading your recent payments…" rows={3} />
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <SectionHeading
        eyebrow="Premium"
        title="Payment status"
        description="LinkGuard activates Premium only after Paystack confirms the transaction."
        action={
          reference ? (
            <Button size="sm" variant="secondary" onClick={() => verification.refetch()} loading={verification.isFetching}>
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Check again
            </Button>
          ) : null
        }
      />

      {verification.isError ? (
        <Alert tone="danger" title="We couldn't verify this payment">
          {verification.error?.message || 'Check your connection and try again. Your payment status has not been assumed.'}
        </Alert>
      ) : null}

      {!payment ? (
        <Card>
          <p className="text-sm text-slate-300">
            {reference ? 'No payment record was found for this reference on your account.' : 'No recent payments were found on your account.'}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button as={Link} to="/app/premium" size="sm">View Premium</Button>
            <Button as={Link} to="/app/premium/checkout" size="sm" variant="secondary">Start checkout</Button>
          </div>
        </Card>
      ) : (
        <>
          <Card>
            <div className="flex items-start gap-3">
              <span className={`inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full ${
                status?.tone === 'success' ? 'bg-emerald-400/10 text-emerald-300'
                  : status?.tone === 'danger' ? 'bg-red-400/10 text-red-300'
                    : 'bg-amber-400/10 text-amber-200'
              }`}>
                <StatusIcon className="h-5 w-5" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold text-white">{status?.title || 'Payment status'}</h2>
                  <Badge tone={status?.tone || 'neutral'}>{payment.status}</Badge>
                </div>
                <p className="mt-1 text-sm leading-6 text-slate-400">
                  {status?.body || 'The payment status is being checked.'}
                </p>
                {payment.rejection_reason ? (
                  <p className="mt-2 rounded-lg bg-red-400/10 p-2 text-xs text-red-200">{payment.rejection_reason}</p>
                ) : null}
              </div>
            </div>

            <dl className="mt-4 grid gap-3 border-t border-line pt-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-slate-500">Plan</dt>
                <dd className="mt-0.5 font-medium text-slate-100">{payment.plan_name}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Amount</dt>
                <dd className="mt-0.5 font-medium text-slate-100">{formatNaira(payment.amount_naira)}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Reference</dt>
                <dd className="mt-0.5 break-all font-mono text-xs text-slate-300">{payment.reference}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Created</dt>
                <dd className="mt-0.5 font-medium text-slate-100">{formatDateTime(payment.submitted_at)}</dd>
              </div>
              {payment.verified_at ? (
                <div>
                  <dt className="text-xs text-slate-500">Verified</dt>
                  <dd className="mt-0.5 font-medium text-slate-100">{formatDateTime(payment.verified_at)}</dd>
                </div>
              ) : null}
            </dl>
          </Card>

          {isWaiting ? (
            <Alert tone="info">
              A successful checkout redirect does not by itself activate Premium. The server is waiting for the provider's verified result.
            </Alert>
          ) : null}

          <div className="flex flex-wrap gap-2">
            <Button as={Link} to="/app/premium" size="sm" variant="secondary">Premium plans</Button>
            {payment.status === 'failed' ? (
              <Button as={Link} to={`/app/premium/checkout?plan=${payment.plan}`} size="sm">Try checkout again</Button>
            ) : null}
            {supportHref ? (
              <Button as="a" href={supportHref} target="_blank" rel="noopener noreferrer" size="sm" variant="secondary">
                <MessageCircle className="h-4 w-4" aria-hidden="true" />
                Contact support
              </Button>
            ) : null}
          </div>
        </>
      )}
    </div>
  )
}
