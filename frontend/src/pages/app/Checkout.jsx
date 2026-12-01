import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeft, Check, Copy, ShieldAlert } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Button, Card, Field, Input, LoadingBlock, SectionHeading, Textarea } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'
import { formatNaira } from '../../lib/format'
import { useToast } from '../../context/ToastContext'

export default function Checkout() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { config } = useConfig()
  const planCode = params.get('plan') || ''

  const { data: checkout, isLoading, isError, error } = useQuery({
    queryKey: ['subscriptions', 'checkout'],
    queryFn: () => api.get('/subscriptions/checkout'),
  })

  const plan = (checkout?.plans || config.plans || []).find((item) => item.code === planCode)
  const [form, setForm] = useState({
    reference: '',
    payer_name: '',
    payer_bank: '',
    paid_at: '',
    transaction_details: '',
  })
  const [formError, setFormError] = useState('')

  const submit = useMutation({
    mutationFn: (payload) => api.post('/subscriptions/payments', payload),
    onSuccess: (payment) => {
      toast.success('Payment submitted for verification.')
      navigate(`/app/premium/pending?payment=${payment.id}`)
    },
    onError: (err) => setFormError(err.message || 'The payment could not be submitted.'),
  })

  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }))

  const copy = async (value, label) => {
    try {
      await navigator.clipboard.writeText(value)
      toast.success(`${label} copied.`)
    } catch {
      toast.error('Could not copy automatically. Select the text and copy it manually.')
    }
  }

  if (isLoading) return <LoadingBlock label="Loading checkout details…" rows={4} />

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
          Checkout is disabled until Premium launches. No payment is required and your free access is unaffected.
        </Alert>
        <Button as={Link} to="/app/premium" variant="secondary">View plans</Button>
      </div>
    )
  }

  if (!plan) {
    return (
      <div className="space-y-3">
        <Alert tone="warning" title="Choose a plan first">
          Select a plan on the Premium page before continuing to checkout.
        </Alert>
        <Button as={Link} to="/app/premium">View plans</Button>
      </div>
    )
  }

  const handleSubmit = (event) => {
    event.preventDefault()
    setFormError('')
    if (form.reference.trim().length < 4) {
      setFormError('Enter the transaction reference from your receipt.')
      return
    }
    if (form.payer_name.trim().length < 2) {
      setFormError('Enter the name on the transferring account.')
      return
    }
    submit.mutate({
      plan: plan.code,
      reference: form.reference.trim(),
      payer_name: form.payer_name.trim(),
      payer_bank: form.payer_bank.trim() || null,
      paid_at: form.paid_at ? new Date(form.paid_at).toISOString() : null,
      transaction_details: form.transaction_details.trim() || null,
    })
  }

  const supportHref = whatsappLink(
    config,
    `Hello LinkGuard, I need help with my Premium payment for the ${plan.name} plan.`,
  )

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Link to="/app/premium" className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-800">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Premium plans
      </Link>

      <SectionHeading
        eyebrow="Checkout"
        title={`Pay for ${plan.name}`}
        description="Transfer the exact amount, then submit the transaction reference for verification."
      />

      <Card className="border-accent-200">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Amount to transfer</p>
            <p className="mt-1 text-3xl font-semibold text-slate-800">{formatNaira(plan.price_naira)}</p>
            <p className="mt-1 text-xs text-slate-500">{plan.duration_label} · one-time manual payment</p>
          </div>
          <span className="rounded-lg bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-900">
            Verify the amount before sending
          </span>
        </div>

        <dl className="mt-4 grid gap-3 rounded-xl bg-ink-950 p-4 sm:grid-cols-3">
          <div>
            <dt className="text-xs text-slate-500">Bank</dt>
            <dd className="mt-0.5 text-sm font-semibold text-slate-800">{checkout.bank_name}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Account number</dt>
            <dd className="mt-0.5 flex items-center gap-1.5 font-mono text-sm font-semibold text-slate-800">
              {checkout.account_number}
              <button
                type="button"
                onClick={() => copy(checkout.account_number, 'Account number')}
                className="rounded p-0.5 text-slate-500 hover:text-slate-800"
                aria-label="Copy account number"
              >
                <Copy className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Account name</dt>
            <dd className="mt-0.5 text-sm font-semibold text-slate-800">{checkout.account_name}</dd>
          </div>
        </dl>

        <details className="mt-3">
          <summary className="cursor-pointer text-xs font-medium text-slate-600">Payment instructions</summary>
          <ol className="mt-2 list-decimal space-y-1 pl-5 text-xs leading-5 text-slate-600">
            {checkout.instructions.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ol>
        </details>
      </Card>

      <Card>
        <h2 className="text-sm font-semibold text-slate-800">Submit your payment reference</h2>
        <p className="mt-1 text-xs leading-5 text-slate-500">
          An administrator will match the reference against the transfer. Premium is never activated automatically.
        </p>
        {formError ? <Alert tone="danger" className="mt-3">{formError}</Alert> : null}
        <form onSubmit={handleSubmit} className="mt-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Transaction reference" htmlFor="payment-reference" required>
              <Input
                id="payment-reference"
                value={form.reference}
                onChange={update('reference')}
                maxLength={120}
                required
                placeholder="e.g. OPAY-123456789"
              />
            </Field>
            <Field label="Name on the sending account" htmlFor="payer-name" required>
              <Input
                id="payer-name"
                value={form.payer_name}
                onChange={update('payer_name')}
                maxLength={160}
                required
              />
            </Field>
            <Field label="Sending bank or wallet" htmlFor="payer-bank">
              <Input id="payer-bank" value={form.payer_bank} onChange={update('payer_bank')} maxLength={120} />
            </Field>
            <Field label="Date and time of transfer" htmlFor="paid-at" hint="Optional, but it speeds up matching.">
              <Input id="paid-at" type="datetime-local" value={form.paid_at} onChange={update('paid_at')} />
            </Field>
          </div>
          <Field label="Anything else we should know?" htmlFor="transaction-details">
            <Textarea
              id="transaction-details"
              value={form.transaction_details}
              onChange={update('transaction_details')}
              rows={2}
              maxLength={1000}
              placeholder="For example: paid from a different name than my account"
            />
          </Field>

          <Alert tone="warning" className="mb-4" title="Before you submit">
            <span className="flex items-start gap-2">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              LinkGuard will never ask for your card number, banking password or OTP. Only send money to the account
              details shown on this page.
            </span>
          </Alert>

          <div className="flex flex-wrap gap-2">
            <Button type="submit" loading={submit.isPending}>
              <Check className="h-4 w-4" aria-hidden="true" />
              Submit for verification
            </Button>
            {supportHref ? (
              <Button as="a" href={supportHref} target="_blank" rel="noopener noreferrer" variant="secondary">
                Ask on WhatsApp
              </Button>
            ) : null}
          </div>
        </form>
      </Card>
    </div>
  )
}
