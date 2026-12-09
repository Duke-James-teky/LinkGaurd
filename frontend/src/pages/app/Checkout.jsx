import { useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeft, CreditCard, ShieldCheck } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { Alert, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { api } from '../../lib/api'
import { formatNaira } from '../../lib/format'
import { useToast } from '../../context/ToastContext'

export default function Checkout() {
  const [params] = useSearchParams()
  const toast = useToast()
  const { config } = useConfig()
  const planCode = params.get('plan') || ''

  const { data: checkout, isLoading, isError, error } = useQuery({
    queryKey: ['subscriptions', 'checkout'],
    queryFn: () => api.get('/subscriptions/checkout'),
  })

  const plan = (checkout?.plans || config.plans || []).find((item) => item.code === planCode)

  const initialize = useMutation({
    mutationFn: async (selectedPlan) => {
      const result = await api.post('/subscriptions/checkout/initialize', { plan: selectedPlan })
      let destination
      try {
        destination = new URL(result.authorization_url)
      } catch {
        throw new Error('Paystack returned an invalid checkout address.')
      }
      if (destination.protocol !== 'https:' || destination.hostname !== 'checkout.paystack.com') {
        throw new Error('Paystack returned an untrusted checkout address. No payment was started.')
      }
      return result
    },
    onSuccess: (result) => {
      window.location.assign(result.authorization_url)
    },
    onError: (err) => toast.error(err.message || 'Secure checkout could not be started.'),
  })

  if (isLoading) return <LoadingBlock label="Loading secure checkout…" rows={3} />

  if (isError) {
    return (
      <div className="space-y-3">
        <Alert tone="danger" title="Checkout is unavailable">{error?.message}</Alert>
        <Button as={Link} to="/app/premium" variant="secondary">Back to plans</Button>
      </div>
    )
  }

  if (!checkout?.premium_enabled) {
    return (
      <div className="space-y-3">
        <Alert tone="warning" title="Premium is not active yet">
          Checkout is disabled until the payment launch is complete. Your free LinkGuard access is unaffected.
          Do not send a transfer or payment while checkout is closed.
        </Alert>
        <Button as={Link} to="/app/premium" variant="secondary">View plans</Button>
      </div>
    )
  }

  if (!plan) {
    return (
      <div className="space-y-3">
        <Alert tone="warning" title="Choose a plan first">
          Select a Premium plan before continuing to secure checkout.
        </Alert>
        <Button as={Link} to="/app/premium">View plans</Button>
      </div>
    )
  }

  const supportHref = whatsappLink(
    config,
    `Hello LinkGuard, I need help with Paystack checkout for the ${plan.name} plan.`,
  )

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Link to="/app/premium" className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-800">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Premium plans
      </Link>

      <SectionHeading
        eyebrow="Secure checkout"
        title={`Continue with ${plan.name}`}
        description="LinkGuard uses Paystack-hosted checkout for one-time NGN payments. Card details and payment credentials are entered only on Paystack."
      />

      <Card className="border-accent-200">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Amount due</p>
            <p className="mt-1 text-3xl font-semibold text-slate-800">{formatNaira(plan.price_naira)}</p>
            <p className="mt-1 text-xs text-slate-500">{plan.duration_label} · one-time payment · NGN</p>
          </div>
          <span className="inline-flex items-center gap-2 rounded-lg bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-800">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Verified by Paystack
          </span>
        </div>
        <div className="mt-4 rounded-xl bg-ink-950 p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <CreditCard className="h-4 w-4" aria-hidden="true" />
            What happens next
          </div>
          <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-xs leading-5 text-slate-600">
            <li>LinkGuard creates a unique payment reference and initializes the transaction on its server.</li>
            <li>You complete the payment on Paystack's secure checkout page.</li>
            <li>Paystack returns you to LinkGuard, which verifies the transaction directly with Paystack.</li>
            <li>Premium activates only after the server confirms the exact amount, NGN currency, reference and account email.</li>
          </ol>
        </div>
        <Alert tone="info" className="mt-3">
          Never share your card PIN, banking password or one-time code with LinkGuard support. LinkGuard does not collect or store card details.
        </Alert>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button
            loading={initialize.isPending}
            disabled={initialize.isPending}
            onClick={() => initialize.mutate(plan.code)}
          >
            <CreditCard className="h-4 w-4" aria-hidden="true" />
            Continue to Paystack
          </Button>
          <Button as={Link} to="/app/premium" variant="secondary">Cancel</Button>
          {supportHref ? (
            <Button as="a" href={supportHref} target="_blank" rel="noopener noreferrer" variant="ghost">
              Contact support
            </Button>
          ) : null}
        </div>
      </Card>
    </div>
  )
}
