import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Cookie, Settings2 } from 'lucide-react'
import { Button, Modal } from './ui'

const STORAGE_KEY = 'lg_cookie_consent'
const VERSION = '2026-12-10'

const DEFAULTS = {
  version: VERSION,
  essential: true,
  preferences: true,
  analytics: false,
  marketing: false,
  decidedAt: null,
}

function readConsent() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (!parsed || parsed.version !== VERSION) return null
    return parsed
  } catch {
    return null
  }
}

export default function CookieConsent() {
  const [consent, setConsent] = useState(null)
  const [ready, setReady] = useState(false)
  const [managing, setManaging] = useState(false)
  const [draft, setDraft] = useState(DEFAULTS)

  useEffect(() => {
    setConsent(readConsent())
    setReady(true)
  }, [])

  const save = (choice) => {
    const record = { ...DEFAULTS, ...choice, version: VERSION, decidedAt: new Date().toISOString() }
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(record))
    } catch {
      // Private browsing can block storage; the choice still applies for this visit.
    }
    setConsent(record)
    setManaging(false)
  }

  if (!ready || consent) return null

  return (
    <>
      <div
        className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-ink-950/95 px-4 py-3 backdrop-blur-xl"
        role="region"
        aria-label="Cookie choices"
      >
        <div className="mx-auto flex max-w-4xl flex-col gap-3 sm:flex-row sm:items-center">
          <Cookie className="hidden h-5 w-5 shrink-0 text-accent-300 sm:block" aria-hidden="true" />
          <p className="flex-1 text-xs leading-5 text-slate-300">
            LinkGuard uses one essential session cookie to keep you signed in and one CSRF cookie to protect
            forms. It sets no analytics or advertising cookies. Read the{' '}
            <Link to="/privacy" className="underline decoration-line underline-offset-4 hover:text-strong">
              Privacy Policy
            </Link>
            .
          </p>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="ghost" onClick={() => setManaging(true)}>
              <Settings2 className="h-3.5 w-3.5" aria-hidden="true" />
              Manage
            </Button>
            <Button size="sm" variant="secondary" onClick={() => save({ ...DEFAULTS, preferences: false })}>
              Reject non-essential
            </Button>
            <Button size="sm" onClick={() => save({ ...DEFAULTS, preferences: true })}>
              Accept all
            </Button>
          </div>
        </div>
      </div>

      <Modal
        open={managing}
        onClose={() => setManaging(false)}
        title="Cookie choices"
        description="Essential cookies are always on. The rest are optional and none is used for tracking."
        footer={
          <>
            <Button variant="secondary" onClick={() => setManaging(false)}>
              Cancel
            </Button>
            <Button onClick={() => save(draft)}>Save choices</Button>
          </>
        }
      >
        <div className="space-y-3">
          <div className="rounded-xl border border-line bg-tint-weak p-3">
            <p className="text-sm font-medium text-slate-200">Essential</p>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              Sign-in session, CSRF protection and your cookie choice. Always on because the site cannot work
              without them.
            </p>
          </div>
          <label className="flex items-start gap-3 rounded-xl border border-line bg-tint-weak p-3">
            <input
              type="checkbox"
              checked={draft.preferences}
              onChange={(event) => setDraft({ ...draft, preferences: event.target.checked })}
              className="mt-0.5 h-4 w-4 rounded border-edge bg-transparent"
            />
            <span>
              <span className="block text-sm font-medium text-slate-200">Preferences</span>
              <span className="mt-1 block text-xs leading-5 text-slate-500">
                Remembers display choices such as this consent decision.
              </span>
            </span>
          </label>
          <div className="rounded-xl border border-line p-3 opacity-70">
            <p className="text-sm font-medium text-slate-300">Analytics — not used</p>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              LinkGuard sets no analytics cookies today. This option stays off and is listed only so the choice
              is clear.
            </p>
          </div>
          <div className="rounded-xl border border-line p-3 opacity-70">
            <p className="text-sm font-medium text-slate-300">Marketing — not used</p>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              LinkGuard sets no advertising or tracking cookies.
            </p>
          </div>
        </div>
      </Modal>
    </>
  )
}
