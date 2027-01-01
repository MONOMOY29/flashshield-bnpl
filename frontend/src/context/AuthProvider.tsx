import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { ApiError, login as apiLogin } from '../services/api'

const AUTH_STORAGE_KEY = 'flashshield-auth-session-v1'

export interface AuthUser {
  username: string
  role: string
}

interface StoredSession {
  token: string
  user: AuthUser
}

function loadStoredSession(): StoredSession | null {
  try {
    const raw = window.sessionStorage.getItem(AUTH_STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as Partial<StoredSession>
    if (
      typeof parsed?.token === 'string' &&
      parsed.token.length > 0 &&
      typeof parsed.user?.username === 'string' &&
      typeof parsed.user?.role === 'string'
    ) {
      return { token: parsed.token, user: parsed.user }
    }
    return null
  } catch {
    return null
  }
}

interface AuthContextValue {
  token: string | null
  user: AuthUser | null
  isAuthenticated: boolean
  isAuthenticating: boolean
  authError: string | null
  signIn: (username: string, password: string) => Promise<boolean>
  signOut: () => void
  clearAuthError: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<StoredSession | null>(loadStoredSession)
  const [isAuthenticating, setIsAuthenticating] = useState(false)
  const [authError, setAuthError] = useState<string | null>(null)

  const signIn = useCallback(async (username: string, password: string) => {
    setIsAuthenticating(true)
    setAuthError(null)
    try {
      const res = await apiLogin({ username, password })
      const next: StoredSession = {
        token: res.access_token,
        user: { username: res.username, role: res.role },
      }
      try {
        window.sessionStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(next))
      } catch {
        // ignore storage errors
      }
      setSession(next)
      return true
    } catch (err) {
      if (err instanceof ApiError) {
        setAuthError(err.detail)
      } else if (err instanceof Error) {
        setAuthError(err.message)
      } else {
        setAuthError('Unable to reach backend authentication endpoint.')
      }
      return false
    } finally {
      setIsAuthenticating(false)
    }
  }, [])

  const signOut = useCallback(() => {
    try {
      window.sessionStorage.removeItem(AUTH_STORAGE_KEY)
    } catch {
      // ignore storage errors
    }
    setSession(null)
    setAuthError(null)
  }, [])

  const clearAuthError = useCallback(() => setAuthError(null), [])

  const value = useMemo<AuthContextValue>(
    () => ({
      token: session?.token ?? null,
      user: session?.user ?? null,
      isAuthenticated: Boolean(session?.token),
      isAuthenticating,
      authError,
      signIn,
      signOut,
      clearAuthError,
    }),
    [session, isAuthenticating, authError, signIn, signOut, clearAuthError],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
