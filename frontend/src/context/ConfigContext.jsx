import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'

const FALLBACK = {
  app_name: 'LinkGuard',
  environment: 'production',
  password_min_length: 10,
  premium_enabled: false,
  trial_days: 7,
  ai_assistant_enabled: false,
  screenshot_available: false,
  whatsapp_number: '',
  whatsapp_link: '',
  support_message_template: 'Hello LinkGuard, I need assistance with my Premium subscription payment.',
  opay_account_number: null,
  opay_account_name: null,
  plans: [],
  ai_enabled: false,
  threat_intel_providers: [],
  version: '',
}

const ConfigContext = createContext({ config: FALLBACK, loading: true, refresh: () => {} })

export function ConfigProvider({ children }) {
  const [config, setConfig] = useState(FALLBACK)
  const [loading, setLoading] = useState(true)

  const refresh = useCallback(async () => {
    try {
      const data = await api.get('/public/config')
      setConfig({ ...FALLBACK, ...data })
    } catch (error) {
      console.error('Public configuration could not be loaded', error)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const value = useMemo(() => ({ config, loading, refresh }), [config, loading, refresh])
  return <ConfigContext.Provider value={value}>{children}</ConfigContext.Provider>
}

export function useConfig() {
  return useContext(ConfigContext)
}

export function whatsappLink(config, message) {
  if (!config?.whatsapp_link) return ''
  const text = message || config.support_message_template || ''
  return `${config.whatsapp_link}?text=${encodeURIComponent(text)}`
}
