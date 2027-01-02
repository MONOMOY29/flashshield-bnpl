import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'

interface AuthContextValue {
  accessToken: string | null
  username: string | null
  setSession: (token: string, username: string) => void
  clearSession: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  // Kept strictly in React memory; never persisted to localStorage or sessionStorage.
  const [accessToken, setAccessToken] = useState<string | null>(null)
  const [username, setUsername] = useState<string | null>(null)

  const value = useMemo<AuthContextValue>(
    () => ({
      accessToken,
      username,
      setSession: (token: string, user: string) => {
        setAccessToken(token)
        setUsername(user)
      },
      clearSession: () => {
        setAccessToken(null)
        setUsername(null)
      },
    }),
    [accessToken, username],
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
