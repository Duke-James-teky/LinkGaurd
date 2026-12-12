import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowUpRight,
  BookOpen,
  Check,
  Copy,
  ExternalLink,
  ImagePlus,
  Loader2,
  Mic,
  Plus,
  RotateCcw,
  Send,
  ShieldCheck,
  Square,
  Trash2,
} from 'lucide-react'
import { api } from '../../lib/api'
import Markdown, { copyText } from '../../components/Markdown'
import AssistantMark from '../../components/AssistantMark'
import { Alert, Badge, Button } from '../../components/ui'

const INTRO = {
  id: 'intro',
  role: 'assistant',
  intro: true,
  content:
    'Hello. I am the LinkGuard Assistant. Ask me anything — science, writing, code, history or everyday questions. I am also strong on cybersecurity and on this workspace.',
  sources: [],
  actions: [],
  lessons: [],
}

const STARTER_PROMPTS = [
  'Explain photosynthesis in simple terms',
  'Help me write a short professional email',
  'What is phishing and how do I spot it?',
  'How does the LinkGuard risk score work?',
]

function SourceList({ sources }) {
  if (!sources?.length) return null
  return (
    <div className="mt-4 border-t border-line pt-3">
      <p className="text-2xs font-semibold uppercase tracking-[0.12em] text-slate-500">Sources</p>
      <ol className="mt-2 space-y-1.5">
        {sources.map((source) => (
          <li key={source.url}>
            <a
              href={source.url}
              target="_blank"
              rel="noopener noreferrer nofollow"
              className="group flex items-start gap-2.5 text-sm leading-6 text-slate-300 transition-colors hover:text-strong"
            >
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-line text-2xs text-slate-500 group-hover:border-accent-300 group-hover:text-accent-200">
                {source.index}
              </span>
              <span className="min-w-0">
                <span className="block underline decoration-line underline-offset-4 group-hover:decoration-accent-400/60">
                  {source.title}
                </span>
                {source.domain ? (
                  <span className="mt-0.5 flex items-center gap-1 text-xs text-slate-500">
                    {source.domain}
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </span>
                ) : null}
              </span>
            </a>
          </li>
        ))}
      </ol>
    </div>
  )
}

function AssistantMessage({ message, onRetry, isLast }) {
  const [copied, setCopied] = useState(false)

  const copy = async () => {
    const ok = await copyText(message.content)
    if (!ok) return
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1800)
  }

  return (
    <article className="group flex gap-3 sm:gap-4" aria-label="Assistant message">
      <AssistantMark size="sm" className="mt-0.5" />
      <div className="min-w-0 flex-1">
        <p className="mb-1 text-xs font-medium text-slate-500">LinkGuard Assistant</p>
        <Markdown content={message.content} className="prose-chat" />

        <SourceList sources={message.sources} />

        {message.lessons?.length ? (
          <div className="mt-3">
            <p className="text-2xs font-semibold uppercase tracking-[0.12em] text-slate-500">Related lessons</p>
            <ul className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1">
              {message.lessons.map((lesson) => (
                <li key={lesson.slug}>
                  <Link
                    to={`/app/learn/${lesson.slug}`}
                    className="inline-flex items-center gap-1.5 text-sm text-accent-300 underline decoration-accent-400/30 underline-offset-4 hover:text-accent-200"
                  >
                    <BookOpen className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                    {lesson.title}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {message.actions?.length ? (
          <div className="mt-3 flex flex-wrap gap-2">
            {message.actions.map((action) => (
              <Link
                key={action.path}
                to={action.path}
                className="inline-flex items-center gap-1 rounded-lg border border-line bg-tint-weak px-2.5 py-1 text-sm text-slate-300 transition-colors hover:border-accent-300 hover:text-strong"
              >
                {action.label}
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            ))}
          </div>
        ) : null}

        {message.knowledge_topics?.length ? (
          <p className="mt-3 text-2xs text-slate-600">
            LinkGuard reference used: {message.knowledge_topics.join(' · ')}
          </p>
        ) : null}

        <div className="mt-2 flex items-center gap-1">
          <button
            type="button"
            onClick={copy}
            className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs text-slate-500 transition-colors hover:bg-tint hover:text-slate-200 focus-visible:bg-tint"
            aria-label={copied ? 'Answer copied' : 'Copy answer'}
          >
            {copied ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : <Copy className="h-3.5 w-3.5" aria-hidden="true" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
          {isLast && onRetry ? (
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs text-slate-500 transition-colors hover:bg-tint hover:text-slate-200"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Retry
            </button>
          ) : null}
        </div>
      </div>
    </article>
  )
}

function UserMessage({ message }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[85%] rounded-2xl rounded-br-md bg-tint-strong px-4 py-2.5 text-sm leading-6 text-slate-100">
        <p className="whitespace-pre-wrap break-words">{message.content}</p>
      </div>
    </div>
  )
}

export default function Assistant() {
  const [searchParams] = useSearchParams()
  const scanId = searchParams.get('scan')
  const [messages, setMessages] = useState([INTRO])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [failedQuestion, setFailedQuestion] = useState('')
  const [stopped, setStopped] = useState(false)
  const abortRef = useRef(null)
  const listRef = useRef(null)
  const inputRef = useRef(null)
  const lastQuestion = useRef('')
  const fileInputRef = useRef(null)
  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])
  const timerRef = useRef(null)
  const recordedBlobRef = useRef(null)

  const [image, setImage] = useState(null)
  const [imageBusy, setImageBusy] = useState(false)
  const [attachmentError, setAttachmentError] = useState('')
  const [recording, setRecording] = useState(false)
  const [recordSeconds, setRecordSeconds] = useState(0)
  const [recordedUrl, setRecordedUrl] = useState('')
  const [voiceBusy, setVoiceBusy] = useState(false)
  const [voiceNote, setVoiceNote] = useState('')
  const [imageQuota, setImageQuota] = useState(null)
  const [imagePrompt, setImagePrompt] = useState('')
  const [generatingImage, setGeneratingImage] = useState(false)
  const [generatedImages, setGeneratedImages] = useState([])
  const [generatedImageUrls, setGeneratedImageUrls] = useState({})

  const { data: status } = useQuery({
    queryKey: ['assistant', 'status'],
    queryFn: () => api.get('/assistant/status'),
  })

  const { data: scan } = useQuery({
    queryKey: ['scans', scanId],
    queryFn: () => api.get(`/scans/${scanId}`),
    enabled: Boolean(scanId),
    retry: false,
  })

  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight
  }, [messages, sending])

  useEffect(() => {
    inputRef.current?.focus()
  }, [])

  useEffect(() => {
    if (status?.image_quota) setImageQuota(status.image_quota)
  }, [status?.image_quota])

  useEffect(() => {
    let cancelled = false
    const objectUrls = []
    setGeneratedImageUrls({})
    Promise.all(
      generatedImages.map(async (item) => {
        try {
          const response = await api.raw(`/assistant/images/${item.id}`)
          const objectUrl = URL.createObjectURL(await response.blob())
          if (cancelled) {
            URL.revokeObjectURL(objectUrl)
            return
          }
          objectUrls.push(objectUrl)
          setGeneratedImageUrls((current) => ({ ...current, [item.id]: objectUrl }))
        } catch {
          // Keep the gallery usable; an expired or unavailable image gets a placeholder.
        }
      }),
    )
    return () => {
      cancelled = true
      objectUrls.forEach((url) => URL.revokeObjectURL(url))
    }
  }, [generatedImages])

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current)
      if (mediaRecorderRef.current?.state === 'recording') mediaRecorderRef.current.stop()
      if (recordedUrl) URL.revokeObjectURL(recordedUrl)
    }
    // Release the microphone and blob URL only when the page unmounts.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const uploadImage = async (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setAttachmentError('')
    setImageBusy(true)
    try {
      const form = new FormData()
      form.append('file', file)
      const data = await api.upload('/assistant/images', form)
      setImage(data)
      setImageQuota(data.quota)
    } catch (err) {
      setAttachmentError(err.message || 'The image could not be uploaded.')
    } finally {
      setImageBusy(false)
    }
  }

  const removeImage = async () => {
    const current = image
    setImage(null)
    if (current?.id) {
      api.delete(`/assistant/images/${current.id}`).catch(() => {})
    }
  }

  const generateImage = async () => {
    const prompt = imagePrompt.trim()
    if (!prompt || generatingImage || unavailable || !status?.image_generation_enabled) return
    setGeneratingImage(true)
    setAttachmentError('')
    try {
      const data = await api.post('/assistant/images/generate', { prompt })
      setGeneratedImages((current) => [data, ...current].slice(0, 6))
      setImageQuota(data.quota)
      setImagePrompt('')
    } catch (err) {
      setAttachmentError(err.message || 'The image could not be generated.')
    } finally {
      setGeneratingImage(false)
    }
  }

  const stopTracks = () => {
    mediaRecorderRef.current?.stream?.getTracks().forEach((track) => track.stop())
  }

  const startRecording = async () => {
    setAttachmentError('')
    setVoiceNote('')
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setAttachmentError('This browser cannot record audio. Use a modern browser, or type your question.')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      chunksRef.current = []
      const recorder = new MediaRecorder(stream)
      recorder.ondataavailable = (event) => {
        if (event.data?.size) chunksRef.current.push(event.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        recordedBlobRef.current = blob
        setRecordedUrl(URL.createObjectURL(blob))
        stopTracks()
        setRecording(false)
        if (timerRef.current) window.clearInterval(timerRef.current)
      }
      mediaRecorderRef.current = recorder
      recorder.start()
      setRecording(true)
      setRecordSeconds(0)
      timerRef.current = window.setInterval(() => {
        setRecordSeconds((value) => {
          if (value >= 119) {
            recorder.stop()
            return value + 1
          }
          return value + 1
        })
      }, 1000)
    } catch (err) {
      const message =
        err?.name === 'NotAllowedError'
          ? 'Microphone permission was denied. Allow it in the browser settings to record a message.'
          : err?.name === 'NotFoundError'
            ? 'No microphone was found on this device.'
            : 'The microphone could not be started.'
      setAttachmentError(message)
      setRecording(false)
      stopTracks()
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.stop()
    }
  }

  const discardRecording = () => {
    if (recordedUrl) URL.revokeObjectURL(recordedUrl)
    setRecordedUrl('')
    recordedBlobRef.current = null
    setRecordSeconds(0)
    setVoiceNote('')
    setAttachmentError('')
  }

  const sendVoice = async () => {
    if (!recordedBlobRef.current) return
    setVoiceBusy(true)
    setAttachmentError('')
    setVoiceNote('')
    try {
      const form = new FormData()
      form.append('file', recordedBlobRef.current, `voice-${Date.now()}.webm`)
      await api.upload('/assistant/voice', form)
    } catch (err) {
      setVoiceNote(err.message || 'The voice message could not be sent.')
    } finally {
      setVoiceBusy(false)
    }
  }

  const unavailable = Boolean(status && !status.available)
  // The intro only appears in the empty state, never as an answer bubble.
  const visibleMessages = messages.filter((message) => !message.intro)

  const resizeInput = useCallback(() => {
    const node = inputRef.current
    if (!node) return
    node.style.height = 'auto'
    node.style.height = `${Math.min(node.scrollHeight, 176)}px`
  }, [])

  const send = async (text, { appendUser = true } = {}) => {
    const question = (text ?? input).trim()
    if (!question || sending) return
    const attachedImage = image
    setError('')
    setStopped(false)
    setFailedQuestion('')
    lastQuestion.current = question

    const history = messages
      .filter((item) => !item.intro)
      .slice(-8)
      .map((item) => ({ role: item.role, content: item.content }))

    if (appendUser) {
      setMessages((current) => [...current, { id: `u-${Date.now()}`, role: 'user', content: question }])
    }
    setInput('')
    resizeInput()
    setSending(true)
    const controller = new AbortController()
    abortRef.current = controller

    try {
      const data = await api.post(
        '/assistant/chat',
        { message: question, history, scan_id: scanId || null, image_id: attachedImage?.id || null },
        { signal: controller.signal },
      )
      setMessages((current) => [
        ...current,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: data.reply,
          ai_generated: data.ai_generated,
          sources: data.sources || [],
          actions: data.actions || [],
          lessons: data.related_lessons || [],
          knowledge_topics: data.knowledge_topics || [],
          research_used: Boolean(data.research_used),
        },
      ])
    } catch (err) {
      if (err.name === 'AbortError') {
        setStopped(true)
        setInput(question)
        resizeInput()
        return
      }
      setError(err.message || 'The assistant could not answer. Please try again.')
      setFailedQuestion(question)
      if (appendUser) setMessages((current) => current.slice(0, -1))
      setInput(question)
      resizeInput()
    } finally {
      abortRef.current = null
      setSending(false)
      if (attachedImage) setImage(null)
    }
  }

  const stop = () => {
    abortRef.current?.abort()
  }

  const retry = () => {
    if (!failedQuestion) return
    send(failedQuestion, { appendUser: true })
  }

  const newConversation = () => {
    abortRef.current?.abort()
    setMessages([INTRO])
    setInput('')
    setError('')
    setFailedQuestion('')
    setStopped(false)
    lastQuestion.current = ''
    inputRef.current?.focus()
  }

  const composerHint = useMemo(() => {
    if (status?.research_enabled) return 'Live web search is on for this assistant. Sources are cited when used.'
    return "Answers use the model's built-in knowledge. No live web search is used."
  }, [status?.research_enabled])

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col">
      <header className="mb-4 flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <AssistantMark size="md" active={sending} />
          <div className="min-w-0">
            <h1 className="truncate text-lg font-semibold tracking-[-0.01em] text-strong sm:text-xl">
              LinkGuard Assistant
            </h1>
            <p className="truncate text-xs text-slate-500">
              {status?.available
                ? `Ready · ${status.model || status.provider}`
                : status?.provider_allowed === false
                  ? 'Paused while provider terms are reviewed'
                  : 'Temporarily unavailable'}
            </p>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {status?.research_enabled ? (
            <Badge tone="accent" className="hidden sm:inline-flex">
              Live sources
            </Badge>
          ) : null}
          <Button variant="secondary" size="sm" onClick={newConversation}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            <span className="hidden sm:inline">New chat</span>
            <span className="sm:hidden">New</span>
          </Button>
        </div>
      </header>

      {scanId ? (
        scan ? (
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-accent-400/20 bg-accent-400/[0.05] px-3.5 py-2.5">
            <div className="min-w-0">
              <p className="text-2xs font-semibold uppercase tracking-[0.12em] text-accent-200">Explaining a scan</p>
              <p className="mt-0.5 truncate text-sm text-slate-200">
                {scan.domain} · {scan.verdict_label} · risk {scan.risk_score}/100
              </p>
            </div>
            <Button as={Link} to={`/app/history/${scan.id}`} size="sm" variant="ghost">
              Open report
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          </div>
        ) : (
          <Alert tone="warning" className="mb-3">
            That scan could not be loaded. You can still ask a general question.
          </Alert>
        )
      ) : null}

      {unavailable ? (
        <Alert tone="warning" className="mb-3" title="The assistant is not answering right now">
          {status?.notice || 'The AI provider is unavailable. The scanner, Learn Center and the rest of LinkGuard still work.'}
        </Alert>
      ) : null}

      <div className="flex h-[calc(100dvh-13rem)] min-h-[30rem] flex-col overflow-hidden rounded-2xl border border-line bg-ink-900/40">
        <div
          ref={listRef}
          className="flex-1 space-y-7 overflow-y-auto px-4 py-5 sm:px-6 sm:py-6"
          role="log"
          aria-live="polite"
          aria-label="Assistant conversation"
        >
          {messages.length === 1 ? (
            <div className="flex h-full flex-col items-center justify-center py-6 text-center">
              <AssistantMark size="lg" className="mb-4" />
              <h2 className="text-xl font-semibold tracking-[-0.01em] text-strong">How can I help?</h2>
              <p className="mt-1.5 max-w-md text-sm leading-6 text-slate-400">
                Ask about any subject, or about LinkGuard and online safety. There is no category to choose and no
                question list to match.
              </p>
              <div className="mt-5 grid w-full max-w-lg gap-2 sm:grid-cols-2">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => send(prompt)}
                    disabled={sending || unavailable}
                    className="rounded-xl border border-line bg-tint-weak px-3.5 py-2.5 text-left text-sm leading-6 text-slate-300 transition-colors hover:border-accent-300 hover:bg-tint hover:text-strong disabled:opacity-50"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            visibleMessages.map((message, index) =>
              message.role === 'user' ? (
                <UserMessage key={message.id || index} message={message} />
              ) : (
                <AssistantMessage
                  key={message.id || index}
                  message={message}
                  isLast={index === visibleMessages.length - 1 && !sending}
                  onRetry={() => send(lastQuestion.current, { appendUser: false })}
                />
              ),
            )
          )}

          {generatedImages.length ? (
            <div className="space-y-3">
              {generatedImages.map((item) => (
                <figure key={item.id} className="mx-auto max-w-lg overflow-hidden rounded-xl border border-line bg-ink-950/50">
                  <img
                    src={generatedImageUrls[item.id] || undefined}
                    alt="Image generated by the LinkGuard Assistant"
                    className="max-h-[32rem] w-full object-contain"
                  />
                  <figcaption className="space-y-1 border-t border-line px-3 py-2.5">
                    <p className="text-xs leading-5 text-slate-300">{item.prompt}</p>
                    <p className="text-2xs text-slate-500">
                      {item.model || 'GPT Image'} · Private image · Expires {new Date(item.expires_at).toLocaleString()}
                    </p>
                  </figcaption>
                </figure>
              ))}
            </div>
          ) : null}

          {sending ? (
            <div className="flex items-center gap-3 text-sm text-slate-400" role="status" aria-live="polite">
              <AssistantMark size="sm" active />
              <span className="flex items-center gap-2">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-accent-300" aria-hidden="true" />
                Thinking…
              </span>
            </div>
          ) : null}
        </div>

        <div className="border-t border-line bg-ink-950/40 px-3 pb-3 pt-3 sm:px-4 sm:pb-4">
          {status?.image_generation_enabled ? (
            <div className="mb-3 rounded-xl border border-line bg-ink-900/60 p-3">
              <label htmlFor="assistant-image-prompt" className="mb-1.5 block text-xs font-medium text-slate-300">
                Create an image
              </label>
              <div className="flex gap-2">
                <input
                  id="assistant-image-prompt"
                  value={imagePrompt}
                  maxLength={3000}
                  onChange={(event) => setImagePrompt(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter') {
                      event.preventDefault()
                      generateImage()
                    }
                  }}
                  placeholder="Describe the image you want to create…"
                  className="min-w-0 flex-1 rounded-lg border border-line bg-ink-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-accent-400 focus:outline-none"
                  disabled={generatingImage || unavailable}
                />
                <Button
                  type="button"
                  size="sm"
                  onClick={generateImage}
                  loading={generatingImage}
                  disabled={!imagePrompt.trim() || generatingImage || unavailable}
                >
                  Create
                </Button>
              </div>
              <p className="mt-1.5 text-2xs leading-5 text-slate-500">
                Generated images are private and expire automatically. Image generation uses your daily image allowance.
              </p>
            </div>
          ) : null}
          {error ? (
            <Alert tone="danger" className="mb-2">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <span>{error}</span>
                {failedQuestion ? (
                  <Button size="sm" variant="secondary" onClick={retry}>
                    <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                    Try again
                  </Button>
                ) : null}
              </div>
            </Alert>
          ) : null}
          {stopped ? (
            <p className="mb-2 text-xs text-slate-400" role="status">
              Answer stopped. Your question is back in the box, ready to edit or send again.
            </p>
          ) : null}

          <form
            onSubmit={(event) => {
              event.preventDefault()
              send()
            }}
            className="rounded-2xl border border-line bg-ink-900/70 p-1.5 shadow-inner-glow transition-colors focus-within:border-accent-400/60"
          >
            <label htmlFor="assistant-input" className="sr-only">
              Message LinkGuard Assistant
            </label>

            <input
              ref={fileInputRef}
              id="assistant-image-input"
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif"
              className="sr-only"
              onChange={uploadImage}
            />

            {attachmentError ? (
              <p className="mx-1 mb-1 rounded-lg border border-red-400/25 bg-red-500/[0.08] px-2.5 py-1.5 text-xs text-red-200" role="alert">
                {attachmentError}
              </p>
            ) : null}
            {voiceNote ? (
              <p className="mx-1 mb-1 rounded-lg border border-amber-400/25 bg-amber-500/[0.07] px-2.5 py-1.5 text-xs leading-5 text-amber-200" role="status">
                {voiceNote}
              </p>
            ) : null}

            {image ? (
              <div className="mx-1 mb-1 flex items-center gap-2 rounded-lg border border-line bg-tint-weak p-2">
                <img
                  src={''}
                  alt="Attached image"
                  className="h-10 w-10 rounded-md border border-line object-cover"
                />
                <span className="min-w-0 flex-1 text-xs text-slate-400">
                  Image ready · {image.width}×{image.height} · expires {new Date(image.expires_at).toLocaleTimeString()}
                </span>
                <button
                  type="button"
                  onClick={removeImage}
                  className="rounded-md p-1 text-slate-500 hover:bg-tint hover:text-slate-200"
                  aria-label="Remove attached image"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              </div>
            ) : null}

            {recording ? (
              <div className="mx-1 mb-1 flex items-center gap-2 rounded-lg border border-red-400/30 bg-red-500/[0.08] px-2.5 py-1.5" role="status">
                <span className="h-2 w-2 animate-pulse rounded-full bg-red-400" aria-hidden="true" />
                <span className="text-xs text-red-200">Recording · {recordSeconds}s</span>
                <button
                  type="button"
                  onClick={stopRecording}
                  className="ml-auto rounded-md border border-line px-2 py-0.5 text-xs text-slate-200 hover:bg-tint"
                >
                  Stop recording
                </button>
              </div>
            ) : null}

            {recordedUrl && !recording ? (
              <div className="mx-1 mb-1 space-y-1.5 rounded-lg border border-line bg-tint-weak p-2">
                <audio src={recordedUrl} controls className="w-full" aria-label="Voice message preview" />
                <div className="flex items-center gap-1.5">
                  <Button type="button" size="sm" variant="secondary" onClick={sendVoice} loading={voiceBusy}>
                    Send voice message
                  </Button>
                  <Button type="button" size="sm" variant="ghost" onClick={discardRecording}>
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Delete
                  </Button>
                  <span className="text-2xs text-slate-500">{recordSeconds}s recorded</span>
                </div>
              </div>
            ) : null}

            <div className="flex items-center gap-1 px-1.5 pt-1">
              {status?.vision_enabled ? (
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={imageBusy || unavailable}
                  className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs text-slate-500 transition-colors hover:bg-tint hover:text-slate-200 disabled:opacity-50"
                  aria-label="Attach an image"
                >
                  {imageBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> : <ImagePlus className="h-3.5 w-3.5" aria-hidden="true" />}
                  Image
                </button>
              ) : null}
              <button
                type="button"
                onClick={recording ? stopRecording : startRecording}
                disabled={voiceBusy || !status?.voice_enabled}
                title={status?.voice_note || 'Voice input is not available yet.'}
                className={`inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs transition-colors hover:bg-tint disabled:opacity-50 ${
                  recording ? 'text-red-300' : 'text-slate-500 hover:text-slate-200'
                }`}
                aria-label={recording ? 'Stop recording' : 'Record a voice message'}
              >
                <Mic className="h-3.5 w-3.5" aria-hidden="true" />
                {recording ? 'Recording…' : 'Voice'}
              </button>
              {status && !status.voice_enabled ? (
                <span className="text-2xs text-slate-500">{status.voice_note}</span>
              ) : null}
              {imageQuota ? (
                <span className="ml-auto text-2xs text-slate-600">
                  {imageQuota.remaining} of {imageQuota.limit} image actions left today
                </span>
              ) : null}
            </div>
            <textarea
              id="assistant-input"
              ref={inputRef}
              rows={1}
              value={input}
              maxLength={status?.max_input_chars || 2000}
              onChange={(event) => {
                setInput(event.target.value)
                resizeInput()
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  send()
                }
                if (event.key === 'Escape' && sending) stop()
              }}
              placeholder="Ask anything — a subject, a task, or your LinkGuard scans…"
              className="max-h-44 w-full resize-none border-0 bg-transparent px-3 py-2.5 text-sm leading-6 text-slate-100 placeholder:text-slate-500 focus:outline-none"
              disabled={unavailable}
              aria-describedby="assistant-composer-hint"
            />
            <div className="flex items-center justify-between gap-2 px-1.5 pb-0.5">
              <p id="assistant-composer-hint" className="hidden text-2xs text-slate-500 sm:block">
                Enter to send · Shift + Enter for a new line
              </p>
              <span className="text-2xs text-slate-600 sm:hidden">{input.length}/{(status?.max_input_chars || 2000)}</span>
              <div className="flex items-center gap-1.5">
                {sending ? (
                  <Button type="button" variant="secondary" size="sm" onClick={stop}>
                    <Square className="h-3.5 w-3.5" aria-hidden="true" />
                    Stop
                  </Button>
                ) : null}
                <Button
                  type="submit"
                  size="sm"
                  disabled={!input.trim() || unavailable}
                  className="rounded-xl"
                  aria-label="Send message"
                >
                  <Send className="h-4 w-4" aria-hidden="true" />
                  <span className="hidden sm:inline">Send</span>
                </Button>
              </div>
            </div>
          </form>

          <p className="mt-2 flex items-start gap-1.5 text-2xs leading-5 text-slate-500">
            <ShieldCheck className="mt-0.5 h-3 w-3 shrink-0" aria-hidden="true" />
            <span>
              {composerHint} Never send passwords, one-time codes or card details. Verdicts and scores always come
              from the scanner.
            </span>
          </p>
        </div>
      </div>
    </div>
  )
}
