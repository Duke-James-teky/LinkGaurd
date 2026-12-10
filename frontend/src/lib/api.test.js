import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from './api'

function jsonResponse(status, value) {
  return {
    status,
    ok: status >= 200 && status < 300,
    headers: { get: () => 'application/json' },
    json: async () => value,
    text: async () => JSON.stringify(value),
  }
}

describe('API session refresh', () => {
  beforeEach(() => {
    document.cookie = 'lg_csrf=; Max-Age=0; path=/'
  })

  afterEach(() => {
    document.cookie = 'lg_csrf=; Max-Age=0; path=/'
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('renews an expired session and retries the original mutation with the rotated CSRF token', async () => {
    document.cookie = 'lg_csrf=csrf-old; path=/'
    const calls = []
    const refreshedSession = { user: { id: 'member-1', role: 'user' } }
    const sessionRefreshed = vi.fn()
    window.addEventListener('linkguard:session-refreshed', sessionRefreshed)

    const fetchMock = vi.fn(async (url, options) => {
      calls.push({ url, options })
      if (url.endsWith('/auth/refresh')) {
        expect(options.method).toBe('POST')
        expect(options.headers['X-CSRF-Token']).toBe('csrf-old')
        document.cookie = 'lg_csrf=csrf-new; path=/'
        return jsonResponse(200, refreshedSession)
      }

      if (calls.filter((call) => call.url.endsWith('/users/profile')).length === 1) {
        return jsonResponse(401, {
          error: { code: 'token_expired', message: 'Your session has expired.' },
        })
      }
      return jsonResponse(200, { saved: true })
    })
    vi.stubGlobal('fetch', fetchMock)

    const result = await api.patch('/users/profile', { headline: 'Member' })

    expect(result).toEqual({ saved: true })
    expect(calls).toHaveLength(3)
    expect(calls[0].options.headers['X-CSRF-Token']).toBe('csrf-old')
    expect(calls[2].options.headers['X-CSRF-Token']).toBe('csrf-new')
    expect(sessionRefreshed).toHaveBeenCalledOnce()
    expect(sessionRefreshed.mock.calls[0][0].detail).toEqual(refreshedSession)
    window.removeEventListener('linkguard:session-refreshed', sessionRefreshed)
  })

  it('does not try to refresh when a sign-in attempt is rejected', async () => {
    const fetchMock = vi.fn(async () => jsonResponse(401, {
      error: { code: 'invalid_credentials', message: 'Invalid email or password.' },
    }))
    const authExpired = vi.fn()
    window.addEventListener('linkguard:auth-expired', authExpired)
    vi.stubGlobal('fetch', fetchMock)

    await expect(api.post('/auth/login', {
      email: 'member@example.com',
      password: 'wrong-password',
    })).rejects.toMatchObject({ status: 401, code: 'invalid_credentials' })

    expect(fetchMock).toHaveBeenCalledOnce()
    expect(authExpired).not.toHaveBeenCalled()
    window.removeEventListener('linkguard:auth-expired', authExpired)
  })

  it('shares one refresh request when several protected requests expire together', async () => {
    document.cookie = 'lg_csrf=csrf-old; path=/'
    let releaseRefresh
    const refreshGate = new Promise((resolve) => {
      releaseRefresh = resolve
    })
    const requestCounts = new Map()
    let refreshCalls = 0

    const fetchMock = vi.fn(async (url) => {
      if (url.endsWith('/auth/refresh')) {
        refreshCalls += 1
        await refreshGate
        document.cookie = 'lg_csrf=csrf-new; path=/'
        return jsonResponse(200, { user: { id: 'member-1' } })
      }

      const count = (requestCounts.get(url) || 0) + 1
      requestCounts.set(url, count)
      return count === 1
        ? jsonResponse(401, { error: { code: 'token_expired', message: 'Expired' } })
        : jsonResponse(200, { path: url })
    })
    vi.stubGlobal('fetch', fetchMock)

    const first = api.get('/private/first')
    const second = api.get('/private/second')

    await vi.waitFor(() => expect(refreshCalls).toBe(1))
    releaseRefresh()

    const results = await Promise.all([first, second])
    expect(refreshCalls).toBe(1)
    expect(results).toHaveLength(2)
    expect(results.every((result) => result.path)).toBe(true)
  })

  it('announces expiry when the refresh cookie is rejected', async () => {
    const fetchMock = vi.fn(async (url) => (
      url.endsWith('/auth/refresh')
        ? jsonResponse(401, { error: { code: 'no_session', message: 'Sign in again.' } })
        : jsonResponse(401, { error: { code: 'token_expired', message: 'Expired' } })
    ))
    const authExpired = vi.fn()
    window.addEventListener('linkguard:auth-expired', authExpired)
    vi.stubGlobal('fetch', fetchMock)

    await expect(api.get('/private/data')).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(authExpired).toHaveBeenCalledOnce()
    window.removeEventListener('linkguard:auth-expired', authExpired)
  })
})
