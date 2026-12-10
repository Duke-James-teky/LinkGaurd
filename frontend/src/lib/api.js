const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

let refreshPromise = null

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'request_failed', details = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

function readCookie(name) {
  if (typeof document === 'undefined') return null
  const match = document.cookie.match(new RegExp(\`(?:^|; )\${name}=([^;]*)\`))
  return match ? decodeURIComponent(match[1]) : null
}

function dispatch(name, detail) {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent(name, detail === undefined ? undefined : { detail }))
}

// Validation errors arrive as a list of { field, message } entries; turn them into
// a lookup so forms can show the message for the field the user needs to fix.
function normalizeDetails(details) {
  if (!details) return null
  if (!Array.isArray(details)) return details
  const fields = {}
  for (const item of details) {
    const field = item?.field || 'form'
    if (!fields[field]) fields[field] = item?.message || 'Invalid value'
  }
  return { fields, list: details }
}

async function parseBody(response) {
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      return await response.json()
    } catch {
      return null
    }
  }
  if (contentType.includes('text/')) {
    return await response.text()
  }
  return null
}

function isSessionEndpoint(path) {
  return [
    '/auth/login',
    '/auth/register',
    '/auth/google',
    '/auth/refresh',
    '/auth/forgot-password',
    '/auth/reset-password',
    '/auth/verify-email',
  ].some((endpoint) => path.split('?')[0] === endpoint)
    || path.split('?')[0] === '/webhooks/paystack'
}

function buildHeaders(method, headers) {
  const result = { Accept: 'application/json', ...headers }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase())) {
    const csrf = readCookie('lg_csrf')
    if (csrf) result['X-CSRF-Token'] = csrf
  }
  return result
}

async function sendRequest(path, { method, payload, headers, signal }) {
  try {
    return await fetch(\`\${API_BASE}\${path}\`, {
      method,
      credentials: 'include',
      headers: buildHeaders(method, headers),
      body: payload,
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError('The LinkGuard service could not be reached. Check your connection and try again.', {
      code: 'network_error',
    })
  }
}

async function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      let response
      try {
        const csrf = readCookie('lg_csrf')
        const headers = { Accept: 'application/json' }
        if (csrf) headers['X-CSRF-Token'] = csrf
        response = await fetch(\`\${API_BASE}/auth/refresh\`, {
          method: 'POST',
          credentials: 'include',
          headers,
        })
      } catch (error) {
        throw new ApiError('The LinkGuard service could not be reached. Check your connection and try again.', {
          code: 'network_error',
        })
      }

      if (response.status === 401 || response.status === 403) return false
      if (!response.ok) {
        const body = await parseBody(response)
        const error = body?.error || {}
        throw new ApiError(error.message || 'Your session could not be renewed. Please try again.', {
          status: response.status,
          code: error.code || 'session_refresh_failed',
          details: normalizeDetails(error.details),
        })
      }

      const session = await parseBody(response)
      dispatch('linkguard:session-refreshed', session)
      return true
    })().finally(() => {
      refreshPromise = null
    })
  }
  return refreshPromise
}

export async function request(path, options = {}) {
  const { method = 'GET', body, headers = {}, signal, raw = false } = options
  const isForm = typeof FormData !== 'undefined' && body instanceof FormData
  const payload = body === undefined || isForm ? body : JSON.stringify(body)
  const finalHeaders = { ...headers }
  if (body !== undefined && !isForm) finalHeaders['Content-Type'] = 'application/json'

  let response = await sendRequest(path, {
    method,
    payload,
    headers: finalHeaders,
    signal,
  })

  if (response.status === 401 && !isSessionEndpoint(path)) {
    const refreshed = await refreshSession()
    if (refreshed) {
      // Rebuild headers after refresh because the CSRF cookie is rotated too.
      response = await sendRequest(path, {
        method,
        payload,
        headers: finalHeaders,
        signal,
      })
    } else {
      dispatch('linkguard:auth-expired')
    }
  }

  if (response.status === 204) return null
  if (raw && response.ok) return response

  const data = await parseBody(response)
  if (!response.ok) {
    const error = data?.error || {}
    if (response.status === 401 && !isSessionEndpoint(path)) {
      dispatch('linkguard:auth-expired')
    }
    throw new ApiError(error.message || 'The request could not be completed.', {
      status: response.status,
      code: error.code || 'request_failed',
      details: normalizeDetails(error.details),
    })
  }
  return data
}

export const api = {
  get: (path, options) => request(path, { ...options, method: 'GET' }),
  post: (path, body, options) => request(path, { ...options, method: 'POST', body }),
  patch: (path, body, options) => request(path, { ...options, method: 'PATCH', body }),
  put: (path, body, options) => request(path, { ...options, method: 'PUT', body }),
  delete: (path, options) => request(path, { ...options, method: 'DELETE' }),
  upload: (path, formData, options) => request(path, { ...options, method: 'POST', body: formData }),
  raw: (path, options) => request(path, { ...options, method: 'GET', raw: true }),
}

export function apiBase() {
  return API_BASE
}
