import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { CheckCircle2, Clock, MessageCircle, ShieldCheck, Sparkles } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { formatDate, formatNaira } from '../../lib/format'
import { PLAN_LABELS } from '../../lib/constants'

const PAYMENT_STATUS_TONES = {
  INITIALIZING: 'info',
  PENDING: 'warning',
  VERIFIED: 'success',
  REJECTED: 'danger',
  initializing: 'info',
  pending: 'warning',
  activated: 'success',
  failed: 'danger',
  verification_failed: 'danger',
  rejected: 'danger',
  awaiting_verification: 'warning',
  verified: 'success',
}

export default function Premium() {
  const { config } = useConfig()
  const { data: subscription, isLoading } = useQuery({
    queryKey: ['subscriptions', 'me'],
    queryFn: () => api.get('/subscriptions/me'),
  })
  const { data: payments } = useQuery({
    queryKey: ['subscriptions', 'payments'],
    queryFn: () => api.get('/subscriptions/payments?page_size=5'),
  })

  const plans = config.plans || []
  const supportHref = whatsappLink(config, 'Hello LinkGuard, I have a question about Premium.')

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Premium"
        title="Deeper inspection, when you need it"
        description="Premium extends the free workspace. Checkout uses Paystack and activates only after the server verifies the payment."
      />

      {!config.premium_enabled ? (
        <Alert tone="warning" title="Premium is not active yet">
          The plans and prices below are published, but checkout is disabled until the launch is complete. Your free
          access continues to work as normal, and nothing is charged.
        </Alert>
      ) : null}

      {isLoading ? (
        <LoadingBlock label="Loading your subscription…" rows={2} />
      ) : subscription ? (
        <Card className={subscription.is_premium ? 'border-accent-400/30 bg-accent-400/[0.06]' : ''}>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Your plan</p>
              <p className="mt-1 text-lg font-semibold text-slate-800">
                {subscription.is_premium
                  ? PLAN_LABELS[subscription.plan] || subscription.plan
                  : subscription.is_trial
                    ? 'Full-access trial'
                    : 'LinkGuard Free'}
              </p>
              <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-slate-600">
                <Badge tone={subscription.is_premium ? 'accent' : subscription.is_trial ? 'warning' : 'neutral'}>
                  {subscription.access_level || subscription.status}
                </Badge>
                {subscription.days_remaining !== null && subscription.days_remaining !== undefined ? (
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                    {subscription.days_remaining} days remaining
                  </span>
                ) : null}
                {subscription.current_period_end ? (
                  <span>Renews/ends {formatDate(subscription.current_period_end)}</span>
                ) : null}
              </div>
            </div>
            {subscription.is_premium ? (
              <Badge tone="success" icon={ShieldCheck}>Premium active</Badge>
            ) : null}
          </div>
          <div className="mt-3 grid gap-3 border-t border-line pt-3 text-xs text-slate-400 sm:grid-cols-3">
            <p>
              <span className="block font-medium text-slate-700">Trial</span>
              {subscription.is_trial
                ? `${subscription.days_remaining ?? 0} of ${subscription.trial_days || config.trial_days} days left`
                : subscription.trial_used
                  ? 'Already used'
                  : 'Not started'}
            </p>
            <p>
              <span className="block font-medium text-slate-700">Payment method</span>
              Paystack hosted checkout, verified on the server
            </p>
            <p>
              <span className="block font-medium text-slate-700">Auto-renewal</span>
              None — there is no automatic charge
            </p>
          </div>
        </Card>
      ) : null}

      <div className="grid gap-4 md:grid-cols-3">
        {plans.map((plan) => (
          <Card
            key={plan.code}
            className={`relative flex flex-col transition-colors ${
              plan.popular
                ? 'border-signal-400 bg-gradient-to-b from-signal-blue/[0.14] via-ink-900 to-ink-900 ring-1 ring-accent-400/25'
                : 'hover:border-accent-300'
            }`}
          >
            {plan.popular ? (
              <span className="absolute -top-2.5 left-4 rounded-full bg-gradient-to-r from-accent-300 to-signal-mint px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-onaccent shadow-glow-sm">
                Most popular
              </span>
            ) : null}
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{plan.duration_label}</p>
            <p className="mt-2 text-2xl font-semibold text-slate-800">{formatNaira(plan.price_naira)}</p>
            <p className="mt-1 text-xs text-slate-500">{plan.description}</p>
            <ul className="mt-3 flex-1 space-y-1.5 text-sm text-slate-700">
              {(plan.features || []).map((feature) => (
                <li key={feature} className="flex gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-mint-400" aria-hidden="true" />
                  {feature}
                </li>
              ))}
            </ul>
            <Button
              as={config.premium_enabled ? Link : 'button'}
              to={config.premium_enabled ? `/app/premium/checkout?plan=${plan.code}` : undefined}
              disabled={!config.premium_enabled}
              className="mt-4 w-full"
              size="sm"
            >
              {config.premium_enabled ? 'Choose this plan' : 'Coming soon'}
            </Button>
          </Card>
        ))}
        {!plans.length ? (
          <Card className="md:col-span-3">
            <p className="text-sm text-slate-600">Plan information could not be loaded. Please try again shortly.</p>
          </Card>
        ) : null}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <Sparkles className="h-4 w-4 text-accent-700" aria-hidden="true" />
            How checkout works
          </h2>
          <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-sm leading-6 text-slate-600">
            <li>Choose a plan. The server fixes the amount and currency before checkout starts.</li>
            <li>Pay on the secure Paystack page. LinkGuard never receives your card details.</li>
            <li>Return to LinkGuard, which verifies the transaction directly with Paystack.</li>
            <li>Premium activates only after that verification succeeds. A browser redirect alone never unlocks it.</li>
          </ol>
          <p className="mt-3 text-xs leading-5 text-slate-500">
            Checkout stays closed until launch, and no card is stored by LinkGuard.
          </p>
        </Card>

        <Card>
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-800">Recent payments</h2>
            {supportHref ? (
              <a
                href={supportHref}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs font-medium text-accent-700 hover:text-accent-800"
              >
                <MessageCircle className="h-3.5 w-3.5" aria-hidden="true" />
                Ask about a payment
              </a>
            ) : null}
          </div>
          {payments?.items?.length ? (
            <ul className="mt-2 divide-y divide-line">
              {payments.items.map((payment) => (
                <li key={payment.id} className="flex items-center justify-between gap-2 py-2.5">
                  <div>
                    <p className="text-sm font-medium text-slate-800">{payment.plan_name}</p>
                    <p className="font-mono text-[11px] text-slate-500">{payment.reference}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs font-medium text-slate-700">{formatNaira(payment.amount_naira)}</p>
                    <Badge tone={PAYMENT_STATUS_TONES[payment.status] || 'neutral'}>{payment.status}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-slate-500">No payment has been submitted from this account.</p>
          )}
        </Card>
      </div>
    </div>
  )
}
