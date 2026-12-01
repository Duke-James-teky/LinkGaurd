import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { Alert, Button, LoadingBlock, Modal } from '../../components/ui'
import ScanDetailView from '../../components/ScanDetailView'
import { useToast } from '../../context/ToastContext'

export default function ScanDetail() {
  const { scanId } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const queryClient = useQueryClient()
  const [confirmOpen, setConfirmOpen] = useState(false)

  const { data: scan, isLoading, isError, error } = useQuery({
    queryKey: ['scan', scanId],
    queryFn: () => api.get(`/scans/${scanId}`),
    enabled: Boolean(scanId),
  })

  const remove = useMutation({
    mutationFn: () => api.delete(`/scans/${scanId}`),
    onSuccess: () => {
      toast.success('Scan deleted.')
      queryClient.invalidateQueries({ queryKey: ['scans'] })
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'stats'] })
      navigate('/app/history', { replace: true })
    },
    onError: (err) => toast.error(err.message || 'The scan could not be deleted.'),
  })

  if (isLoading) return <LoadingBlock label="Loading scan report…" rows={5} />

  if (isError || !scan) {
    return (
      <div className="space-y-4">
        <Alert tone="danger" title="This scan is not available">
          {error?.message || 'It may have been deleted, or it belongs to another account.'}
        </Alert>
        <Button as="a" href="/app/history" variant="secondary">Back to history</Button>
      </div>
    )
  }

  return (
    <>
      <ScanDetailView scan={scan} showBack onDelete={() => setConfirmOpen(true)} />
      <Modal
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        title="Delete this scan?"
        description={`The report for ${scan.domain} will be removed permanently.`}
        footer={
          <>
            <Button variant="secondary" onClick={() => setConfirmOpen(false)} disabled={remove.isPending}>
              Cancel
            </Button>
            <Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate()}>
              Delete scan
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">This action cannot be undone.</p>
      </Modal>
    </>
  )
}
