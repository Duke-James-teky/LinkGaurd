import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(true)
  const queryClient = useQueryClient()

  const reload = useCallback(async () => {
    try {
      const data = await api.get('/auth/me')
      setSession(data)
      return data
    } catch (error) {
      if (error.status !== 401) {
        // Surface unexpected failures only in the console; the UI stays signed out.
        console.error('Session check failed', error)
      }
      setSession(null)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    reload()
  }, [reload])

  useEffect(() => {
    const handleExpired = () => {
      setSession(null)
      queryClient.clear()
    }
    const handleSessionRefreshed = (event) => {
      if (event.detail && typeof event.detail === 'object') {
        setSession(event.detail)
      }
    }
    window.addEventListener('linkguard:auth-expired', handleExpired)
    window.addEventListener('linkguard:session-refreshed', handleSessionRefreshed)
    return () => {
      window.removeEventListener('linkguard:auth-expired', handleExpired)
      window.removeEventListener('linkguard:session-refreshed', handleSessionRefreshed)
    }
  }, [queryClient])

  const login = useCallback(
    async (email, password) => {
      const data = await api.post('/auth/login', { email, password })
      queryClient.clear()
      setSession(data)
      return data
    },
    [queryClient],
  )

  const register = useCallback(
    async (payload) => {
      const data = await api.post('/auth/register', payload)
      queryClient.clear()
      setSession(data)
      return data
    },
    [queryClient],
  )

  // Google sign-in ends in the same LinkGuard session as email sign-in.
  const loginWithGoogle = useCallback(
    async (credential, options = {}) => {
      const data = await api.post('/auth/google', { credential, ...options })
      queryClient.clear()
      setSession(data)
      return data
    },
    [queryClient],
  )

  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      setSession(null)
      queryClient.clear()
    }
  }, [queryClient])

  const updateOnboarding = useCallback((onboarding) => {
    setSession((current) => (current ? { ...current, onboarding } : current))
  }, [])

  const value = useMemo(
    () => ({
      session,
      user: session?.user ?? null,
      subscription: session?.subscription ?? null,
      onboarding: session?.onboarding ?? null,
      loading,
      isAdmin: session?.user?.role === 'admin',
      login,
      loginWithGoogle,
      register,
      logout,
      reload,
      setSession,
      updateOnboarding,
    }),
    [session, loading, login, loginWithGoogle, register, logout, reload, updateOnboarding],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
