import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Alert, Button, Card, LoadingBlock, SectionHeading } from '../../components/ui'
import { api } from '../../lib/api'

export default function PaymentCallback() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const reference = params.get('reference') || params.get('trxref') || ''

  const verification = useQuery({
    queryKey: ['subscriptions', 'verify-returned-payment', reference],
    queryFn: () => api.post('/subscriptions/payments/verify', { reference }),
    enabled: Boolean(reference),
    retry: 1,
    refetchOnWindowFocus: false,
  })

  useEffect(() => {
    if (verification.data?.id) {
      navigate(`/app/premium/pending?payment=${encodeURIComponent(verification.data.id)}`, { replace: true })
    }
  }, [verification.data, navigate])

  if (!reference) {
    return (
      <div className="space-y-3">
        <Alert tone="warning" title="Payment reference not found">
          Paystack did not return a transaction reference. No payment is considered successful until LinkGuard verifies it.
        </Alert>
        <Button as={Link} to="/app/premium" variant="secondary">Return to Premium</Button>
      </div>
    )
  }

  if (verification.isLoading || verification.isFetching) {
    return <LoadingBlock label="Verifying your payment directly with Paystack…" rows={3} />
  }

  if (verification.isError) {
    return (
      <div className="space-y-3">
        <SectionHeading eyebrow="Payment verification" title="We could not verify the payment yet" />
        <Alert tone="warning" title="No activation has been recorded">
          {verification.error?.message || 'The provider could not confirm this payment. You can safely retry verification.'}
        </Alert>
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => verification.refetch()} loading={verification.isFetching}>Retry verification</Button>
          <Button as={Link} to="/app/premium" variant="secondary">Back to Premium</Button>
        </div>
      </div>
    )
  }

  return (
    <Card>
      <SectionHeading eyebrow="Payment verification" title="Checking your payment" />
      <p className="mt-2 text-sm text-slate-600">LinkGuard is confirming the transaction with Paystack. Please keep this page open.</p>
    </Card>
  )
}
