import { useEffect, useRef, useState } from 'react'
import { Camera, CameraOff, ImageUp, QrCode, ScanLine, ShieldAlert, Upload } from 'lucide-react'
import { useMutation } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { Alert, Badge, Button, Card, SectionHeading, Textarea } from '../../components/ui'
import ScanResult from '../../components/ScanResult'
import { useToast } from '../../context/ToastContext'

const TYPE_LABELS = {
  url: 'Website URL',
  text: 'Plain text',
  email: 'Email address',
  phone: 'Phone number',
  wifi: 'Wi-Fi configuration',
  vcard: 'Contact card',
  sms: 'SMS message',
  geo: 'Location',
  unknown: 'Unknown content',
}

export default function QrScanner() {
  const toast = useToast()
  const [mode, setMode] = useState('upload')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [payload, setPayload] = useState('')
  const [cameraOn, setCameraOn] = useState(false)
  const [cameraError, setCameraError] = useState('')
  const [result, setResult] = useState(null)
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const frameRef = useRef(0)

  const scan = useMutation({
    mutationFn: (formData) => api.upload('/qr/scan', formData),
    onSuccess: (data) => {
      setResult(data)
      if (data.scan) toast.success('QR code decoded and destination scanned.')
      else toast.info('QR code decoded. No destination scan was run.')
    },
    onError: (error) => toast.error(error.message || 'The QR code could not be processed.'),
  })

  const stopCamera = () => {
    if (frameRef.current) cancelAnimationFrame(frameRef.current)
    frameRef.current = 0
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    setCameraOn(false)
  }

  useEffect(() => stopCamera, [])

  const startCamera = async () => {
    setCameraError('')
    if (!('BarcodeDetector' in window)) {
      setCameraError(
        'This browser does not support in-page QR detection. Upload a photo of the code instead.',
      )
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      setCameraOn(true)
      const detector = new window.BarcodeDetector({ formats: ['qr_code'] })
      const tick = async () => {
        if (!streamRef.current || !videoRef.current) return
        try {
          const codes = await detector.detect(videoRef.current)
          if (codes.length > 0) {
            setPayload(codes[0].rawValue)
            stopCamera()
            toast.info('QR code detected. Review the contents before scanning.')
            return
          }
        } catch {
          // A single failed frame is normal; keep looking.
        }
        frameRef.current = requestAnimationFrame(tick)
      }
      frameRef.current = requestAnimationFrame(tick)
    } catch {
      stopCamera()
      setCameraError('Camera access was refused or is unavailable on this device.')
    }
  }

  const onFile = (event) => {
    const selected = event.target.files?.[0]
    if (!selected) return
    if (preview) URL.revokeObjectURL(preview)
    setFile(selected)
    setPreview(URL.createObjectURL(selected))
    setResult(null)
  }

  const submitFile = (event) => {
    event.preventDefault()
    if (!file) {
      toast.error('Choose a QR code image first.')
      return
    }
    const form = new FormData()
    form.append('file', file)
    form.append('scan_now', 'true')
    setResult(null)
    scan.mutate(form)
  }

  const submitPayload = (event) => {
    event.preventDefault()
    if (!payload.trim()) {
      toast.error('Paste the QR contents first.')
      return
    }
    const form = new FormData()
    form.append('payload', payload.trim())
    form.append('scan_now', 'true')
    setResult(null)
    scan.mutate(form)
  }

  const reset = () => {
    setResult(null)
    setFile(null)
    if (preview) URL.revokeObjectURL(preview)
    setPreview('')
    setPayload('')
  }

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="QR Scanner"
        title="See where a QR code really goes"
        description="Decode an image or use your camera, inspect the destination, then decide. LinkGuard never opens the link automatically."
      />

      <Card>
        <div className="flex gap-2">
          <Button
            size="sm"
            variant={mode === 'upload' ? 'primary' : 'secondary'}
            onClick={() => { setMode('upload'); stopCamera() }}
          >
            <ImageUp className="h-4 w-4" aria-hidden="true" />
            Upload image
          </Button>
          <Button
            size="sm"
            variant={mode === 'camera' ? 'primary' : 'secondary'}
            onClick={() => setMode('camera')}
          >
            <Camera className="h-4 w-4" aria-hidden="true" />
            Use camera
          </Button>
          <Button
            size="sm"
            variant={mode === 'payload' ? 'primary' : 'secondary'}
            onClick={() => { setMode('payload'); stopCamera() }}
          >
            <ScanLine className="h-4 w-4" aria-hidden="true" />
            Paste contents
          </Button>
        </div>

        <div className="mt-4">
          {mode === 'upload' ? (
            <form onSubmit={submitFile}>
              <label
                htmlFor="qr-file"
                className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-edge bg-white/[0.02] px-4 py-8 text-center transition-colors hover:border-accent-300 hover:bg-accent-400/[0.04]"
              >
                <Upload className="h-7 w-7 text-slate-400" aria-hidden="true" />
                <span className="mt-2 text-sm font-medium text-slate-800">Choose a QR code image</span>
                <span className="mt-1 text-xs text-slate-500">PNG, JPEG or WebP, up to 5 MB</span>
                <input
                  id="qr-file"
                  type="file"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  className="sr-only"
                  onChange={onFile}
                />
              </label>
              {preview ? (
                <div className="mt-4 flex flex-col items-center gap-2">
                  <img
                    src={preview}
                    alt="Selected QR code preview"
                    className="max-h-48 w-auto rounded-lg border border-edge bg-white/[0.045] p-2"
                  />
                  <p className="max-w-full truncate text-xs text-slate-500">{file?.name}</p>
                </div>
              ) : null}
              <Button type="submit" className="mt-4" loading={scan.isPending} disabled={!file}>
                <QrCode className="h-4 w-4" aria-hidden="true" />
                Decode and scan destination
              </Button>
            </form>
          ) : null}

          {mode === 'camera' ? (
            <div>
              <div className="relative overflow-hidden rounded-xl border border-line bg-ink-950">
                <video
                  ref={videoRef}
                  muted
                  playsInline
                  className="aspect-video w-full object-cover"
                  aria-label="Camera preview for QR scanning"
                />
                {cameraOn ? (
                  <div className="pointer-events-none absolute inset-0 flex items-center justify-center" aria-hidden="true">
                    <div className="relative h-44 w-44 max-w-[70%]">
                      <span className="absolute -left-0.5 -top-0.5 h-9 w-9 rounded-tl-xl border-l-2 border-t-2 border-accent-400 shadow-glow-sm" />
                      <span className="absolute -right-0.5 -top-0.5 h-9 w-9 rounded-tr-xl border-r-2 border-t-2 border-accent-400 shadow-glow-sm" />
                      <span className="absolute -bottom-0.5 -left-0.5 h-9 w-9 rounded-bl-xl border-b-2 border-l-2 border-accent-400 shadow-glow-sm" />
                      <span className="absolute -bottom-0.5 -right-0.5 h-9 w-9 rounded-br-xl border-b-2 border-r-2 border-accent-400 shadow-glow-sm" />
                      <span className="absolute inset-x-2 top-0 h-12 animate-scan bg-gradient-to-b from-transparent via-accent-400/70 to-transparent" />
                    </div>
                  </div>
                ) : (
                  <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 p-4 text-center text-slate-400">
                    <CameraOff className="h-7 w-7" aria-hidden="true" />
                    <p className="text-sm">Camera preview is off</p>
                  </div>
                )}
                <p className="absolute inset-x-0 bottom-2 text-center text-[11px] font-medium text-slate-300">
                  {cameraOn ? 'Hold the QR code inside the frame' : 'Start the camera to scan a code'}
                </p>
              </div>
              {cameraError ? <Alert tone="warning" className="mt-3">{cameraError}</Alert> : null}
              <div className="mt-3 flex flex-wrap gap-2">
                {!cameraOn ? (
                  <Button type="button" onClick={startCamera}>
                    <Camera className="h-4 w-4" aria-hidden="true" />
                    Start camera
                  </Button>
                ) : (
                  <Button type="button" variant="secondary" onClick={stopCamera}>
                    <CameraOff className="h-4 w-4" aria-hidden="true" />
                    Stop camera
                  </Button>
                )}
              </div>
              <p className="mt-2 text-xs leading-5 text-slate-500">
                Camera detection needs a secure context (HTTPS or localhost) and a browser with BarcodeDetector
                support. Nothing is recorded or uploaded unless you choose to scan the detected contents.
              </p>
              {payload ? (
                <div className="mt-3 rounded-xl border border-accent-400/25 bg-accent-400/[0.07] p-3">
                  <p className="text-xs font-medium text-accent-200">Detected contents</p>
                  <p className="mt-1 break-all font-mono text-xs text-slate-700">{payload}</p>
                  <Button type="button" size="sm" className="mt-2" onClick={submitPayload}>
                    Scan this destination
                  </Button>
                </div>
              ) : null}
            </div>
          ) : null}

          {mode === 'payload' ? (
            <form onSubmit={submitPayload}>
              <label htmlFor="qr-payload" className="mb-1.5 block text-sm font-medium text-slate-700">
                QR contents
              </label>
              <Textarea
                id="qr-payload"
                value={payload}
                onChange={(event) => setPayload(event.target.value)}
                rows={3}
                maxLength={4096}
                placeholder="https://example.com/offer"
              />
              <Button type="submit" className="mt-3" loading={scan.isPending}>
                <QrCode className="h-4 w-4" aria-hidden="true" />
                Decode and scan destination
              </Button>
            </form>
          ) : null}
        </div>

        {scan.isPending ? (
                      <p className="mt-4 flex items-center gap-2 text-sm text-slate-400" role="status">
            <QrCode className="h-4 w-4 animate-pulse text-accent-300" aria-hidden="true" />
            Reading the code and inspecting the destination…
          </p>
        ) : null}
      </Card>

      {result ? (
        <div className="space-y-4">
          <Card>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="accent">{TYPE_LABELS[result.payload_type] || result.payload_type}</Badge>
              {result.decoded ? <Badge tone="success">Image decoded</Badge> : null}
              {!result.scan ? <Badge tone="neutral">Not scanned</Badge> : null}
            </div>
            <p className="mt-2 break-all font-mono text-sm text-slate-700">{result.payload}</p>
            {result.warning ? (
              <p className="mt-3 flex items-start gap-2 rounded-lg bg-amber-50 p-3 text-xs leading-5 text-amber-900">
                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                {result.warning}
              </p>
            ) : null}
          </Card>

          {result.scan ? (
            <ScanResult result={result.scan} savedScanId={result.saved_scan_id} onReset={reset} />
          ) : (
            <Card className="bg-ink-900">
              <p className="text-sm leading-6 text-slate-600">
                This code does not contain a website address, so no destination scan was run. Treat unexpected Wi-Fi,
                payment or contact prompts with caution — verify them through the organisation directly.
              </p>
              <Button variant="secondary" size="sm" className="mt-3" onClick={reset}>
                Scan another code
              </Button>
            </Card>
          )}
        </div>
      ) : null}
    </div>
  )
}
