import { useCallback, useEffect, useRef, useState } from 'react'
import clsx from 'clsx'
import { Loader2 } from 'lucide-react'
import { Button } from './ui'
import { googleClientId, googleConfigured, loadGoogleIdentity } from '../lib/google'

const BUTTON_WIDTH = { min: 240, max: 400 }

function measureWidth(element) {
  const value = element?.clientWidth || BUTTON_WIDTH.max
  return Math.round(Math.min(Math.max(value, BUTTON_WIDTH.min), BUTTON_WIDTH.max))
}

/**
 * Renders Google's official Identity Services button in dark mode.
 *
 * The Google script draws the button in an iframe, so appearance, logo and
 * hover behaviour follow Google's branding rules. This component only handles
 * loading, sizing, disabled/loading states and the credential callback.
 */
export default function GoogleAuthButton({
  text = 'continue_with',
  onCredential,
  onError,
  disabled = false,
  loading = false,
  className,
}) {
  const container = useRef(null)
  const credentialHandler = useRef(onCredential)
  credentialHandler.current = onCredential
  const errorHandler = useRef(onError)
  errorHandler.current = onError
  const [state, setState] = useState(googleConfigured ? 'loading' : 'unconfigured')
  const [attempt, setAttempt] = useState(0)

  const draw = useCallback((google) => {
    const target = container.current
    if (!target) return
    target.innerHTML = ''
    google.accounts.id.initialize({
      client_id: googleClientId,
      callback: (response) => {
        if (response?.credential) credentialHandler.current?.(response.credential)
      },
      ux_mode: 'popup',
      auto_select: false,
      cancel_on_tap_outside: true,
      context: text === 'signup_with' ? 'signup' : 'signin',
    })
    google.accounts.id.renderButton(target, {
      type: 'standard',
      theme: 'filled_black',
      size: 'large',
      text,
      shape: 'rectangular',
      logo_alignment: 'left',
      width: measureWidth(target),
    })
  }, [text])

  useEffect(() => {
    if (!googleConfigured) {
      setState('unconfigured')
      return undefined
    }
    const node = container.current
    let cancelled = false
    setState('loading')
    loadGoogleIdentity()
      .then((google) => {
        if (cancelled) return
        draw(google)
        setState('ready')
      })
      .catch((error) => {
        if (cancelled) return
        setState('error')
        errorHandler.current?.(error)
      })

    const resize = () => {
      if (cancelled || !container.current) return
      draw(window.google)
    }
    let timer = null
    const onResize = () => {
      window.clearTimeout(timer)
      timer = window.setTimeout(resize, 180)
    }
    window.addEventListener('resize', onResize)
    return () => {
      cancelled = true
      window.clearTimeout(timer)
      window.removeEventListener('resize', onResize)
      if (node) node.innerHTML = ''
    }
  }, [attempt, draw])

  if (state === 'unconfigured') {
    if (!import.meta.env.DEV) return null
    return (
      <p className={clsx('rounded-xl border border-line bg-tint-weak px-3 py-2 text-xs text-amber-200', className)}>
        Google sign-in is off: VITE_GOOGLE_CLIENT_ID is missing from the frontend environment.
      </p>
    )
  }

  if (state === 'error') {
    return (
      <div className={clsx('rounded-xl border border-line bg-tint-weak p-3', className)}>
        <p className="text-sm leading-6 text-slate-300">
          Google sign-in is unavailable right now. Check your connection, or use your email and password.
        </p>
        <Button variant="secondary" size="sm" className="mt-2" onClick={() => setAttempt((value) => value + 1)}>
          Try Google again
        </Button>
      </div>
    )
  }

  return (
    <div className={clsx('relative', className)}>
      <div
        ref={container}
        className={clsx(
          'flex min-h-[44px] w-full items-center justify-center',
          (disabled || loading) && 'pointer-events-none opacity-50',
        )}
        aria-hidden={disabled || loading || undefined}
      />
      {(state === 'loading' || loading) && (
        <div className="absolute inset-0 flex items-center justify-center gap-2 rounded-xl bg-ink-900/70 text-sm text-slate-300">
          <Loader2 className="h-4 w-4 animate-spin text-accent-300" aria-hidden="true" />
          {loading ? 'Signing you in…' : 'Loading Google sign-in…'}
        </div>
      )}
      {loading ? (
        <span className="sr-only" role="status">
          Contacting Google
        </span>
      ) : null}
    </div>
  )
}
