import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { CreditCard, Search } from 'lucide-react'
import { api } from '../../lib/api'
import { formatDateTime, formatNaira } from '../../lib/format'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingBlock,
  Pagination,
  SectionHeading,
  Select,
} from '../../components/ui'

const STATUS_TONES = {
  awaiting_payment: 'warning',
  activated: 'success',
  failed: 'danger',
  awaiting_verification: 'warning',
  submitted: 'warning',
  verified: 'success',
  rejected: 'danger',
}

export default function AdminPayments() {
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')

  const params = new URLSearchParams({ page: String(page), page_size: '20' })
  if (status) params.set('status', status)
  if (term) params.set('search', term)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'payments', page, status, term],
    queryFn: () => api.get(`/admin/payments?${params.toString()}`),
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Payment ledger"
        description="Read-only records of Paystack checkouts and verified subscription payments."
      />

      <Alert tone="info" title="Gateway verification">
        Paystack confirms transactions directly with the backend. This ledger is read-only; administrators cannot manually activate a payment.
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
            placeholder="Search reference or customer name"
            aria-label="Search payments"
            className="pl-9"
          />
        </div>
        <Select
          value={status}
          onChange={(event) => { setStatus(event.target.value); setPage(1) }}
          aria-label="Filter by payment status"
          className="sm:w-48"
        >
          <option value="">All statuses</option>
          <option value="awaiting_payment">Awaiting payment</option>
          <option value="activated">Activated</option>
          <option value="failed">Failed</option>
        </Select>
        <Button type="submit" variant="secondary">Search</Button>
      </form>

      {isLoading ? <LoadingBlock label="Loading payment records…" rows={4} /> : null}
      {isError ? <Alert tone="danger" title="Payment records could not be loaded">{error?.message}</Alert> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState
          icon={CreditCard}
          title="No payment records"
          description="Paystack checkout attempts and verified payments will appear here."
        />
      ) : null}

      {data?.items?.length ? (
        <>
          <div className="space-y-2">
            {data.items.map((payment) => (
              <Card key={payment.id}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={STATUS_TONES[payment.status] || 'neutral'}>{payment.status}</Badge>
                      <span className="break-all font-mono text-xs text-slate-400">{payment.reference}</span>
                    </div>
                    <p className="mt-1.5 text-sm font-medium text-slate-100">
                      {payment.plan_name} · {formatNaira(payment.amount_naira)}
                    </p>
                    <p className="mt-0.5 text-xs text-slate-400">
                      {payment.user_name || 'Deleted user'} {payment.user_email ? `· ${payment.user_email}` : ''}
                    </p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      Created {formatDateTime(payment.submitted_at)}
                      {payment.verified_at ? ` · Verified ${formatDateTime(payment.verified_at)}` : ''}
                    </p>
                    {payment.rejection_reason ? (
                      <p className="mt-1 text-xs text-red-300">{payment.rejection_reason}</p>
                    ) : null}
                  </div>
                  <span className="text-xs text-slate-500">{payment.currency}</span>
                </div>
              </Card>
            ))}
          </div>
          <Pagination page={page} pages={data.pagination?.pages || 1} onChange={setPage} />
        </>
      ) : null}
    </div>
  )
}
