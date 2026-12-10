import { Link, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, Clock, MessageCircle, RefreshCw, ShieldAlert, XCircle } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { formatDateTime, formatNaira } from '../../lib/format'

const STATUS = {
  initializing: {
    tone: 'warning',
    icon: Clock,
    title: 'Creating your secure checkout',
    body: 'LinkGuard is setting up your Paystack transaction. This status does not mean that a payment has been made.',
  },
  pending: {
    tone: 'warning',
    icon: Clock,
    title: 'Payment is awaiting confirmation',
    body: 'Paystack has not yet confirmed a successful payment. You can check again below.',
  },
  activated: {
    tone: 'success',
    icon: CheckCircle2,
    title: 'Payment verified — Premium is active',
    body: 'Paystack confirmed the transaction and LinkGuard activated your Premium subscription.',
  },
  failed: {
    tone: 'danger',
    icon: XCircle,
    title: 'Payment was not completed',
    body: 'Paystack did not report a successful payment. Check your Paystack receipt before attempting another payment.',
  },
  verification_failed: {
    tone: 'danger',
    icon: ShieldAlert,
    title: 'Payment needs support review',
    body: 'The provider reported a transaction, but its details did not match this LinkGuard checkout. Premium was not activated.',
  },
  awaiting_verification: {
    tone: 'warning',
    icon: Clock,
    title: 'Legacy payment awaiting review',
    body: 'This historic manual payment is awaiting administrator verification.',
  },
  verified: {
    tone: 'success',
    icon: CheckCircle2,
    title: 'Legacy payment verified',
    body: 'This historic manual payment was marked as verified.',
  },
  rejected: {
    tone: 'danger',
    icon: XCircle,
    title: 'Legacy payment was rejected',
    body: 'The historic manual payment reference could not be verified.',
  },
}

export default function PaymentPending() {
  const [params] = useSearchParams()
  const paymentId = params.get('payment')
  const { config } = useConfig()
  const queryClient = useQueryClient()

  const { data: payment, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: paymentId
      ? ['subscriptions', 'payment', paymentId]
      : ['subscriptions', 'payments', 'latest'],
    queryFn: async () => {
      if (paymentId) return api.get(`/subscriptions/payments/${encodeURIComponent(paymentId)}`)
      const result = await api.get('/subscriptions/payments?page_size=1')
      return result.items?.[0] || null
    },
    refetchOnWindowFocus: false,
  })
  const verify = useMutation({
    mutationFn: (reference) => api.post('/subscriptions/payments/verify', { reference }),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['subscriptions', 'payments'] }),
        queryClient.invalidateQueries({ queryKey: ['subscriptions', 'payment', paymentId] }),
        queryClient.invalidateQueries({ queryKey: ['subscriptions', 'me'] }),
      ])
      await refetch()
    },
  })

  if (isLoading) return <LoadingBlock label="Loading payment status…" rows={3} />

  if (isError) {
    return (
      <div className="space-y-3">
        <Alert tone="danger" title="Payment status could not be loaded">{error?.message}</Alert>
        <Button onClick={() => refetch()} loading={isFetching}>Retry</Button>
        <Button as={Link} to="/app/premium" variant="secondary">Return to Premium</Button>
      </div>
    )
  }

  const status = payment ? STATUS[payment.status] || STATUS.pending : null
  const StatusIcon = status?.icon || Clock
  const isPaystackPending = payment?.provider === 'paystack'
    && ['initializing', 'pending'].includes(payment.status)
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
        description="LinkGuard activates Premium only after verifying the payment directly with the provider."
        action={
          <Button size="sm" variant="secondary" onClick={() => refetch()} loading={isFetching}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Refresh
          </Button>
        }
      />

      {!payment ? (
        <Card>
          <p className="text-sm text-slate-600">No payment was found on this account.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button as={Link} to="/app/premium" size="sm">View plans</Button>
          </div>
        </Card>
      ) : (
        <>
          <Card className={status.tone === 'success' ? 'border-emerald-200' : status.tone === 'danger' ? 'border-danger' : 'border-amber-200'}>
            <div className="flex items-start gap-3">
              <span className={`inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full ${
                status.tone === 'success'
                  ? 'bg-emerald-50 text-emerald-700'
                  : status.tone === 'danger'
                    ? 'bg-red-50 text-red-700'
                    : 'bg-amber-50 text-amber-700'
              }`}>
                <StatusIcon className="h-5 w-5" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold text-slate-800">{status.title}</h2>
                  <Badge tone={status.tone}>{payment.status}</Badge>
                </div>
                <p className="mt-1 text-sm leading-6 text-slate-600">{status.body}</p>
                {payment.gateway_response && payment.status === 'verification_failed' ? (
                  <p className="mt-2 rounded-lg bg-red-50 p-2 text-xs text-red-800">{payment.gateway_response}</p>
                ) : null}
                {payment.rejection_reason ? (
                  <p className="mt-2 rounded-lg bg-red-50 p-2 text-xs text-red-800">{payment.rejection_reason}</p>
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
                <dt className="text-xs text-slate-500">Payment provider</dt>
                <dd className="mt-0.5 font-medium text-slate-800">{payment.provider || 'Legacy'}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Reference</dt>
                <dd className="mt-0.5 break-all font-mono text-xs text-slate-800">{payment.reference}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Created</dt>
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

          {isPaystackPending ? (
            <Alert tone="info">
              A browser redirect is not proof of payment. Use the verification button to ask LinkGuard's backend to check this reference with Paystack.
            </Alert>
          ) : null}
          {verify.isError ? (
            <Alert tone="danger" title="Verification could not be completed">
              {verify.error?.message || 'Paystack verification could not be completed. Please try again.'}
            </Alert>
          ) : null}

          <div className="flex flex-wrap gap-2">
            {isPaystackPending ? (
              <Button onClick={() => verify.mutate(payment.reference)} loading={verify.isPending}>
                <RefreshCw className="h-4 w-4" aria-hidden="true" />
                Verify with Paystack
              </Button>
            ) : null}
            <Button as={Link} to="/app/premium" size="sm" variant="secondary">Premium plans</Button>
            {supportHref ? (
              <Button as="a" href={supportHref} target="_blank" rel="noopener noreferrer" size="sm">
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
