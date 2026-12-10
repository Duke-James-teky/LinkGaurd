import { useEffect, useRef, useState } from 'react'
import { Camera, Loader2, Maximize2, Minus, Plus, Trash2, X } from 'lucide-react'
import { api } from '../lib/api'
import { Alert, Button, Modal } from './ui'
import { formatDateTime } from '../lib/format'

export default function ScreenshotViewer({ scan, available = false }) {
  const [shot, setShot] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [open, setOpen] = useState(false)
  const [zoom, setZoom] = useState(1)
  const shotRef = useRef(null)

  useEffect(() => {
    shotRef.current = shot
  }, [shot])

  useEffect(() => {
    setShot(null)
    setError('')
    setLoading(false)
    setOpen(false)
    setZoom(1)
  }, [scan.id])

  useEffect(() => {
    const scanId = scan.id
    return () => {
      if (shotRef.current?.id) {
        api.delete(`/scans/${scanId}/screenshot`).catch(() => {})
      }
    }
    // Read the latest shot through a ref so this cleanup does not capture the
    // initial null state.
  }, [scan.id])

  const capture = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.post(`/scans/${scan.id}/screenshot`)
      shotRef.current = data
      setShot(data)
    } catch (err) {
      setError(err.message || 'A screenshot could not be captured.')
    } finally {
      setLoading(false)
    }
  }

  const discard = async () => {
    const currentShot = shotRef.current || shot
    if (!currentShot) return
    shotRef.current = null
    try {
      await api.delete(`/scans/${scan.id}/screenshot`)
    } catch {
      // Expiry will remove it anyway.
    }
    setShot(null)
    setOpen(false)
  }

  if (!available) {
    return <Alert tone="neutral">Temporary screenshot capture is not configured yet.</Alert>
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" variant="secondary" onClick={capture} loading={loading}>
          {!loading ? <Camera className="h-4 w-4" aria-hidden="true" /> : null}
          {shot ? 'Capture again' : 'Capture screenshot'}
        </Button>
        {shot ? <span className="text-xs text-slate-500">Expires {formatDateTime(shot.expires_at)}</span> : null}
      </div>

      {loading ? (
        <p className="flex items-center gap-2 text-xs text-slate-400" role="status">
          <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
          Loading the page in the isolated renderer…
        </p>
      ) : null}

      {error ? <Alert tone="warning">{error}</Alert> : null}

      {shot && !shot.failed ? (
        <figure className="w-full max-w-sm">
          <button
            type="button"
            onClick={() => {
              setZoom(1)
              setOpen(true)
            }}
            className="group relative block w-full overflow-hidden rounded-xl border border-line bg-ink-950"
            aria-label="Enlarge screenshot"
          >
            <img
              src={shot.image_url}
              alt={`Screenshot of ${scan.domain}`}
              className="max-h-56 w-full object-cover object-top transition-transform duration-300 group-hover:scale-[1.01]"
              loading="lazy"
            />
            <span className="absolute bottom-2 right-2 inline-flex items-center gap-1 rounded-md bg-ink-950/80 px-2 py-1 text-2xs text-slate-200">
              <Maximize2 className="h-3 w-3" aria-hidden="true" />
              Enlarge
            </span>
          </button>
          <figcaption className="mt-1.5 text-2xs text-slate-500">
            Captured {formatDateTime(shot.captured_at)} · private to your account · temporary
          </figcaption>
        </figure>
      ) : null}

      <Modal
        open={open}
        onClose={discard}
        title={`Screenshot of ${scan.domain}`}
        description="This is a still image captured by the isolated renderer. It is not the live website."
        footer={
          <>
            <Button variant="secondary" onClick={discard}>
              <X className="h-4 w-4" aria-hidden="true" />
              Close and delete
            </Button>
            <Button variant="ghost" onClick={discard}>
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              Delete now
            </Button>
          </>
        }
      >
        <div className="flex items-center gap-2 pb-3">
          <Button size="sm" variant="secondary" onClick={() => setZoom((value) => Math.max(0.5, value - 0.25))}>
            <Minus className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="sr-only">Zoom out</span>
          </Button>
          <span className="w-12 text-center text-xs text-slate-400">{Math.round(zoom * 100)}%</span>
          <Button size="sm" variant="secondary" onClick={() => setZoom((value) => Math.min(3, value + 0.25))}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="sr-only">Zoom in</span>
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setZoom(1)}>
            Fit
          </Button>
        </div>
        <div className="max-h-[60vh] overflow-auto rounded-xl border border-line bg-ink-950">
          <img
            src={shot?.image_url}
            alt={`Screenshot of ${scan.domain}`}
            style={{ width: `${zoom * 100}%` }}
            className="block h-auto max-w-none"
          />
        </div>
        <p className="mt-2 text-xs text-slate-500">
          Capture time {shot ? formatDateTime(shot.captured_at) : ''}. The image is deleted when you close this
          viewer, when you delete it, or at its hard expiry time.
        </p>
      </Modal>
    </div>
  )
}
