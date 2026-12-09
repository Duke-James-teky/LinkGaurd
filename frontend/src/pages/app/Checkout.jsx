import { Link, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeft, CreditCard, ShieldCheck } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { formatNaira } from '../../lib/format'

export default function Checkout() {
  const [params] = useSearchParams()
  const planCode = params.get('plan') || ''

  const { data: checkout, isLoading, isError, error } = useQuery({
    queryKey: ['subscriptions', 'checkout'],
    queryFn: () => api.get('/subscriptions/checkout'),
  })

  const plan = checkout?.plans?.find((item) => item.code === planCode)

  const startCheckout = useMutation({
    mutationFn: () => api.post('/subscriptions/payments', { plan: plan.code }),
    onSuccess: (payment) => {
      if (!payment.authorization_url || !payment.authorization_url.startsWith('https://')) {
        throw new Error('Paystack did not return a valid checkout link. Please try again.')
      }
      window.location.assign(payment.authorization_url)
    },
  })

  if (isLoading) return <LoadingBlock label="Preparing secure checkout…" rows={3} />

  if (isError) {
    return (
      <div className="space-y-3">
        <Alert tone="danger" title="Checkout is unavailable">{error?.message || 'Please try again later.'}</Alert>
        <Button as={Link} to="/app/premium" variant="secondary">Back to plans</Button>
      </div>
    )
  }

  if (!checkout?.premium_enabled) {
    return (
      <div className="space-y-3">
        <Alert tone="warning" title="Premium checkout is not open">
          Premium is temporarily unavailable. Your free LinkGuard account remains active. No payment is required.
        </Alert>
        <Button as={Link} to="/app/premium" variant="secondary">View plans</Button>
      </div>
    )
  }

  if (!plan) {
    return (
      <div className="space-y-3">
        <Alert tone="warning" title="Choose a plan first">
          Select a subscription plan before continuing to checkout.
        </Alert>
        <Button as={Link} to="/app/premium">View plans</Button>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Link to="/app/premium" className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Premium plans
      </Link>

      <SectionHeading
        eyebrow="Secure checkout"
        title={plan.name}
        description="You'll complete payment on Paystack's secure hosted checkout page."
      />

      <Card>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Total due</p>
            <p className="mt-1 text-3xl font-semibold text-white">{formatNaira(plan.price_naira)}</p>
            <p className="mt-1 text-sm text-slate-400">{plan.duration_label} · one-time payment</p>
          </div>
          <span className="inline-flex items-center gap-2 rounded-xl border border-emerald-400/20 bg-emerald-400/10 px-3 py-2 text-sm text-emerald-200">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Paystack secured
          </span>
        </div>

        <div className="mt-5 rounded-xl border border-edge bg-white/[0.03] p-4">
          <p className="text-sm font-medium text-slate-200">What happens next?</p>
          <ol className="mt-2 list-decimal space-y-2 pl-5 text-sm leading-6 text-slate-400">
            <li>LinkGuard creates a payment reference for your account.</li>
            <li>You'll be redirected to Paystack to complete payment.</li>
            <li>Paystack notifies LinkGuard and the server verifies the amount and currency.</li>
            <li>Premium activates only after successful verification.</li>
          </ol>
        </div>

        <Alert tone="info" className="mt-4">
          LinkGuard never asks you to send your card number, PIN, password or OTP in a chat or support message.
          Enter payment details only on Paystack's secure checkout page.
        </Alert>

        {startCheckout.isError ? (
          <Alert tone="danger" className="mt-4" title="Could not start checkout">
            {startCheckout.error?.message || 'Please try again.'}
          </Alert>
        ) : null}

        <div className="mt-5 flex flex-wrap gap-2">
          <Button onClick={() => startCheckout.mutate()} loading={startCheckout.isPending}>
            <CreditCard className="h-4 w-4" aria-hidden="true" />
            Continue to Paystack
          </Button>
          <Button as={Link} to="/app/premium" variant="secondary">Cancel</Button>
        </div>
      </Card>
    </div>
  )
}
