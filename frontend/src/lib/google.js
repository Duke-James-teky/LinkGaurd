// Google Identity Services loader for the ID-token flow.
//
// The browser receives a signed ID token from Google and sends it to the
// LinkGuard backend, which verifies it. No client secret is used or needed.
const SCRIPT_ID = 'google-identity-services'
const SCRIPT_SRC = 'https://accounts.google.com/gsi/client?hl=en'

export const googleClientId = (import.meta.env.VITE_GOOGLE_CLIENT_ID || '').trim()
export const googleConfigured = Boolean(googleClientId)

let loadPromise = null

export class GoogleScriptError extends Error {
  constructor(message, code = 'google_script_failed') {
    super(message)
    this.name = 'GoogleScriptError'
    this.code = code
  }
}

/** Load Google's official client once and resolve with window.google. */
export function loadGoogleIdentity() {
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return Promise.reject(new GoogleScriptError('Google sign-in needs a browser.', 'no_browser'))
  }
  if (!googleConfigured) {
    return Promise.reject(
      new GoogleScriptError(
        'Google sign-in is not configured. Add VITE_GOOGLE_CLIENT_ID to the frontend environment.',
        'not_configured',
      ),
    )
  }
  if (window.google?.accounts?.id) return Promise.resolve(window.google)
  if (loadPromise) return loadPromise

  loadPromise = new Promise((resolve, reject) => {
    const existing = document.getElementById(SCRIPT_ID)
    const finish = () => {
      if (window.google?.accounts?.id) {
        resolve(window.google)
      } else {
        loadPromise = null
        reject(new GoogleScriptError('Google sign-in could not start. Please retry.'))
      }
    }
    if (existing) {
      existing.addEventListener('load', finish, { once: true })
      existing.addEventListener(
        'error',
        () => {
          loadPromise = null
          reject(new GoogleScriptError('Google sign-in could not load. Check your connection.'))
        },
        { once: true },
      )
      // A script tag may already be loaded by an earlier page.
      if (existing.dataset.loaded === 'true') finish()
      return
    }

    const script = document.createElement('script')
    script.id = SCRIPT_ID
    script.src = SCRIPT_SRC
    script.async = true
    script.defer = true
    script.onload = () => {
      script.dataset.loaded = 'true'
      finish()
    }
    script.onerror = () => {
      loadPromise = null
      reject(new GoogleScriptError('Google sign-in could not load. Check your connection.'))
    }
    document.head.appendChild(script)
  })
  return loadPromise
}
