const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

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
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : null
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

export async function request(path, options = {}) {
  const { method = 'GET', body, headers = {}, signal, raw = false } = options
  const finalHeaders = { Accept: 'application/json', ...headers }
  const isForm = typeof FormData !== 'undefined' && body instanceof FormData
  let payload = body
  if (body !== undefined && !isForm) {
    finalHeaders['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase())) {
    const csrf = readCookie('lg_csrf')
    if (csrf) finalHeaders['X-CSRF-Token'] = csrf
  }

  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'include',
      headers: finalHeaders,
      body: payload,
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError('The LinkGuard service could not be reached. Check your connection and try again.', {
      code: 'network_error',
    })
  }

  if (response.status === 204) return null
  if (raw && response.ok) return response

  const data = await parseBody(response)
  if (!response.ok) {
    const error = data?.error || {}
    if (response.status === 401 && typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('linkguard:auth-expired'))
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
