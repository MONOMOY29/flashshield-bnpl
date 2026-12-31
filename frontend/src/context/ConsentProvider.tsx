import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

export interface ConsentSettings {
  trace: boolean
  share: boolean
  link: boolean
}

const CONSENT_STORAGE_KEY = 'mir-consent-settings-v1'
const AUDIT_STORAGE_KEY = 'mir-approval-audit-v1'

export const DEFAULT_CONSENT: ConsentSettings = {
  trace: true,
  share: false,
  link: true,
}

function loadStoredConsent(): ConsentSettings {
  try {
    const raw = window.localStorage.getItem(CONSENT_STORAGE_KEY)
    if (!raw) return DEFAULT_CONSENT
    const parsed = JSON.parse(raw)
    return {
      trace: typeof parsed.trace === 'boolean' ? parsed.trace : DEFAULT_CONSENT.trace,
      share: typeof parsed.share === 'boolean' ? parsed.share : DEFAULT_CONSENT.share,
      link: typeof parsed.link === 'boolean' ? parsed.link : DEFAULT_CONSENT.link,
    }
  } catch {
    return DEFAULT_CONSENT
  }
}

interface ConsentContextValue {
  consent: ConsentSettings
  toggleConsent: (key: keyof ConsentSettings) => void
  resetDemoState: () => void
}

const ConsentContext = createContext<ConsentContextValue | undefined>(undefined)

export function ConsentProvider({ children }: { children: ReactNode }) {
  const [consent, setConsent] = useState<ConsentSettings>(loadStoredConsent)

  useEffect(() => {
    try {
      window.localStorage.setItem(CONSENT_STORAGE_KEY, JSON.stringify(consent))
    } catch {
      // Ignore storage write errors
    }
  }, [consent])

  const toggleConsent = (key: keyof ConsentSettings) => {
    setConsent((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  const resetDemoState = () => {
    try {
      window.localStorage.removeItem(AUDIT_STORAGE_KEY)
      window.localStorage.setItem(
        CONSENT_STORAGE_KEY,
        JSON.stringify(DEFAULT_CONSENT),
      )
    } catch {
      // Ignore storage errors
    }
    setConsent(DEFAULT_CONSENT)
  }

  const value = useMemo(
    () => ({ consent, toggleConsent, resetDemoState }),
    [consent],
  )

  return (
    <ConsentContext.Provider value={value}>{children}</ConsentContext.Provider>
  )
}

export function useConsent(): ConsentContextValue {
  const ctx = useContext(ConsentContext)
  if (!ctx) {
    throw new Error('useConsent must be used within a ConsentProvider')
  }
  return ctx
}
