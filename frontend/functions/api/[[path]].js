const API_ORIGIN = 'https://linkguard-api-fl9c.onrender.com'

/**
 * Same-origin API proxy for Cloudflare Pages.
 * Keeps LinkGuard's httpOnly authentication and CSRF cookies first-party
 * while the FastAPI service remains hosted on Render.
 */
export async function onRequest({ request }) {
  const incoming = new URL(request.url)
  if (!incoming.pathname.startsWith('/api/')) {
    return new Response('Not found', { status: 404 })
  }

  const upstreamUrl = new URL(incoming.pathname + incoming.search, API_ORIGIN)
  const headers = new Headers(request.headers)
  for (const name of ['host', 'content-length', 'connection', 'transfer-encoding']) {
    headers.delete(name)
  }

  const init = {
    method: request.method,
    headers,
    redirect: 'manual',
  }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    init.body = request.body
  }

  let upstream
  try {
    upstream = await fetch(new Request(upstreamUrl.toString(), init))
  } catch {
    return new Response(JSON.stringify({
      error: {
        code: 'api_unavailable',
        message: 'The LinkGuard API is temporarily unavailable. Please try again shortly.',
      },
    }), {
      status: 502,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff',
      },
    })
  }

  const responseHeaders = new Headers(upstream.headers)
  // Keep each session cookie separate. Combining Set-Cookie headers can corrupt Expires attributes.
  const setCookies = upstream.headers.getSetCookie?.() || []
  if (setCookies.length) {
    responseHeaders.delete('set-cookie')
    for (const cookie of setCookies) responseHeaders.append('set-cookie', cookie)
  }
  responseHeaders.set('Cache-Control', 'no-store')
  responseHeaders.set('X-Content-Type-Options', 'nosniff')
  responseHeaders.set('Referrer-Policy', 'no-referrer')
  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  })
}
