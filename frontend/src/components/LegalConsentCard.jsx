import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileText, ShieldCheck } from 'lucide-react'
import { api } from '../lib/api'
import { Alert, Button, Card } from './ui'
import { formatDate } from '../lib/format'

/** Shows the published legal versions, what this account accepted, and lets a
 * signed-in user accept a newer version. */
export default function LegalConsentCard() {
  const queryClient = useQueryClient()
  const [error, setError] = useState('')

  const { data } = useQuery({
    queryKey: ['legal', 'status'],
    queryFn: () => api.get('/legal/status'),
  })

  const accept = useMutation({
    mutationFn: () =>
      api.post('/legal/accept', { accept_terms: true, accept_privacy: true }),
    onSuccess: () => {
      setError('')
      queryClient.invalidateQueries({ queryKey: ['legal', 'status'] })
    },
    onError: (err) => setError(err.message || 'The documents could not be accepted. Please try again.'),
  })

  const accepted = data?.accepted || []
  const pending = data?.pending || []

  return (
    <Card>
      <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
        <ShieldCheck className="h-4 w-4 text-emerald-600" aria-hidden="true" />
        Legal documents
      </h2>
      <p className="mt-2 text-sm leading-6 text-slate-600">
        Read the <Link to="/privacy" className="font-medium text-accent-700 hover:text-accent-800">Privacy Policy</Link>{' '}
        and the <Link to="/terms" className="font-medium text-accent-700 hover:text-accent-800">Terms of Service</Link>.
        They explain how LinkGuard handles your data and how the service works.
      </p>

      <ul className="mt-3 space-y-2 text-xs leading-5 text-slate-500">
        {accepted.map((item) => (
          <li key={item.document} className="flex items-start gap-2">
            <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              {item.document === 'terms' ? 'Terms of Service' : 'Privacy Policy'} version {item.version} accepted
              {item.accepted_at ? ` on ${formatDate(item.accepted_at)}` : ''}.
            </span>
          </li>
        ))}
      </ul>

      {pending.length ? (
        <div className="mt-3 space-y-2">
          <Alert tone="info">
            An updated {pending.includes('terms') ? 'Terms of Service' : 'Privacy Policy'} is available. Please review
            it and confirm to continue using your account without interruption.
          </Alert>
          {error ? <Alert tone="danger">{error}</Alert> : null}
          <Button size="sm" onClick={() => accept.mutate()} loading={accept.isPending}>
            I agree
          </Button>
        </div>
      ) : data?.up_to_date ? (
        <p className="mt-3 text-xs text-slate-500">You have accepted the current versions.</p>
      ) : null}
    </Card>
  )
}
