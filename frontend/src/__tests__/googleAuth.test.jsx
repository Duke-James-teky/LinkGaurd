import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { loadGoogleIdentityMock } = vi.hoisted(() => ({
  loadGoogleIdentityMock: vi.fn(),
}))

vi.mock('../lib/google', () => ({
  googleClientId: 'test-client.apps.googleusercontent.com',
  googleConfigured: true,
  loadGoogleIdentity: loadGoogleIdentityMock,
  GoogleScriptError: class GoogleScriptError extends Error {},
}))

vi.mock('../lib/api', () => ({
  api: {
    get: vi.fn(async () => {
      throw Object.assign(new Error('Not signed in'), { status: 401 })
    }),
    post: vi.fn(async () => ({})),
  },
}))

import GoogleAuthButton from '../components/GoogleAuthButton'
import GoogleAccountCard from '../components/GoogleAccountCard'
import SignIn from '../pages/public/SignIn'
import Register from '../pages/public/Register'
import { api } from '../lib/api'
import { AuthProvider } from '../context/AuthContext'
import { ConfigProvider } from '../context/ConfigContext'
import { ToastProvider } from '../context/ToastContext'

function fakeGoogle() {
  const initialize = vi.fn()
  const renderButton = vi.fn()
  return { initialize, renderButton, google: { accounts: { id: { initialize, renderButton } } } }
}

function renderPage(element) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <AuthProvider>
          <ConfigProvider>{element}</ConfigProvider>
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

function signedOutFetch() {
  const error = Object.assign(new Error('Not signed in'), { status: 401 })
  return Promise.reject(error)
}

beforeEach(() => {
  loadGoogleIdentityMock.mockReset()
  api.get.mockReset()
  api.post.mockReset()
  api.get.mockImplementation(signedOutFetch)
  vi.spyOn(console, 'error').mockImplementation(() => {})
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('GoogleAuthButton', () => {
  it('initialises Google Identity Services and renders an official dark button', async () => {
    const { google, initialize, renderButton } = fakeGoogle()
    loadGoogleIdentityMock.mockResolvedValue(google)
    const onCredential = vi.fn()

    render(<GoogleAuthButton text="signup_with" onCredential={onCredential} />)

    await waitFor(() => expect(renderButton).toHaveBeenCalledTimes(1))
    expect(initialize).toHaveBeenCalledTimes(1)
    expect(initialize.mock.calls[0][0]).toMatchObject({
      client_id: 'test-client.apps.googleusercontent.com',
      ux_mode: 'popup',
      auto_select: false,
    })
    expect(renderButton.mock.calls[0][1]).toMatchObject({
      theme: 'filled_black',
      text: 'signup_with',
      size: 'large',
      logo_alignment: 'left',
    })

    act(() => {
      initialize.mock.calls[0][0].callback({ credential: 'google-credential-value' })
    })
    expect(onCredential).toHaveBeenCalledWith('google-credential-value')
  })

  it('ignores a cancelled Google prompt', async () => {
    const { google, initialize } = fakeGoogle()
    loadGoogleIdentityMock.mockResolvedValue(google)
    const onCredential = vi.fn()
    render(<GoogleAuthButton onCredential={onCredential} />)

    await waitFor(() => expect(initialize).toHaveBeenCalled())
    act(() => {
      initialize.mock.calls[0][0].callback({})
    })
    expect(onCredential).not.toHaveBeenCalled()
  })

  it('shows a loading state and blocks the button', () => {
    loadGoogleIdentityMock.mockReturnValue(new Promise(() => {}))
    render(<GoogleAuthButton onCredential={() => {}} loading />)
    expect(screen.getByText('Signing you in…')).toBeTruthy()
  })

  it('offers a retry when Google scripts fail to load', async () => {
    loadGoogleIdentityMock.mockRejectedValueOnce(new Error('blocked by network'))
    const { google } = fakeGoogle()
    loadGoogleIdentityMock.mockResolvedValue(google)

    render(<GoogleAuthButton onCredential={() => {}} />)
    const retry = await screen.findByRole('button', { name: 'Try Google again' })
    expect(screen.getByText(/Google sign-in is unavailable right now/)).toBeTruthy()

    fireEvent.click(retry)
    await waitFor(() => expect(loadGoogleIdentityMock).toHaveBeenCalledTimes(2))
  })
})

describe('Sign in page', () => {
  it('keeps email and password sign-in next to Google', async () => {
    const { google, initialize } = fakeGoogle()
    loadGoogleIdentityMock.mockResolvedValue(google)

    renderPage(<SignIn />)

    expect(await screen.findByLabelText('Email address')).toBeTruthy()
    expect(screen.getByLabelText('Password')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Forgot your password?' })).toBeTruthy()
    expect(screen.getByText('OR')).toBeTruthy()

    await waitFor(() => expect(initialize).toHaveBeenCalled())
    expect(initialize.mock.calls[0][0].context).toBe('signin')
  })
})

describe('Google account settings', () => {
  function renderCard() {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    return render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <AuthProvider>
            <GoogleAccountCard />
          </AuthProvider>
        </ToastProvider>
      </QueryClientProvider>,
    )
  }

  it('connects Google only when the password is confirmed', async () => {
    api.get.mockImplementation(async (path) => {
      if (path === '/auth/google/status') {
        return { configured: true, linked: false, email: null, has_password: true, can_disconnect: false }
      }
      return signedOutFetch()
    })
    const { google, initialize } = fakeGoogle()
    loadGoogleIdentityMock.mockResolvedValue(google)
    api.post.mockResolvedValue({ linked: true })

    renderCard()
    expect(await screen.findByText('Not connected')).toBeTruthy()
    expect(screen.getByLabelText('Confirm with your LinkGuard password')).toBeTruthy()

    await waitFor(() => expect(initialize).toHaveBeenCalled())
    act(() => {
      initialize.mock.calls[0][0].callback({ credential: 'link-credential' })
    })
    expect(api.post).not.toHaveBeenCalled()
    expect(screen.getByText('Enter your LinkGuard password to confirm this change.')).toBeTruthy()

    fireEvent.change(screen.getByLabelText('Confirm with your LinkGuard password'), {
      target: { value: 'LocalPassword99' },
    })
    act(() => {
      initialize.mock.calls[0][0].callback({ credential: 'link-credential' })
    })
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith('/auth/google/link', {
        credential: 'link-credential',
        password: 'LocalPassword99',
      }),
    )
  })

  it('shows the connected account and explains how to disconnect', async () => {
    api.get.mockImplementation(async (path) => {
      if (path === '/auth/google/status') {
        return {
          configured: true,
          linked: true,
          email: 'owner@example.com',
          has_password: false,
          can_disconnect: false,
        }
      }
      return signedOutFetch()
    })
    renderCard()
    expect(await screen.findByText('Connected')).toBeTruthy()
    expect(screen.getByText('owner@example.com')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Disconnect Google' })).toBeNull()
    expect(screen.getByText(/Set a LinkGuard password above before disconnecting/)).toBeTruthy()
  })
})

describe('Register page', () => {
  it('keeps the email form and asks for agreement before Google sign-up', async () => {
    const { google, initialize } = fakeGoogle()
    loadGoogleIdentityMock.mockResolvedValue(google)

    renderPage(<Register />)

    expect(await screen.findByLabelText('Full name')).toBeTruthy()
    expect(screen.getByLabelText('Email address')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Create account' })).toBeTruthy()
    expect(screen.getByText('OR')).toBeTruthy()
    await waitFor(() => expect(initialize).toHaveBeenCalled())
    expect(initialize.mock.calls[0][0].context).toBe('signup')

    const hint = screen.getByText(/Tick the Terms and Privacy agreement below/)
    expect(hint).toBeTruthy()

    fireEvent.click(screen.getByRole('checkbox', { name: /I agree to the Terms of Service/i }))
    await waitFor(() =>
      expect(screen.queryByText(/Tick the Terms and Privacy agreement below/)).toBeNull(),
    )
  })
})
