import { useState, type FormEvent } from 'react'
import {
  Bell,
  ChevronDown,
  LogIn,
  LogOut,
  Menu,
  Monitor,
  Moon,
  Search,
  Sun,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthProvider'
import { useTheme } from '../../context/ThemeProvider'
import type { ThemePreference } from '../../types/theme'

interface TopNavbarProps {
  onOpenMobileMenu: () => void
}

const THEME_OPTIONS: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
]

export function TopNavbar({ onOpenMobileMenu }: TopNavbarProps) {
  const navigate = useNavigate()
  const { preference, setPreference } = useTheme()
  const { user, isAuthenticated, isAuthenticating, authError, signIn, signOut } =
    useAuth()
  const [searchQuery, setSearchQuery] = useState('')
  const [username, setUsername] = useState('demo_user')
  const [password, setPassword] = useState('')
  const [activeMenu, setActiveMenu] = useState<'notifications' | 'profile' | null>(
    null,
  )

  const handleLoginSubmit = async (e: FormEvent) => {
    e.preventDefault()
    const ok = await signIn(username.trim(), password)
    if (ok) {
      setPassword('')
      setActiveMenu(null)
    }
  }

  const handleSearchSubmit = (event: FormEvent) => {
    event.preventDefault()
    const trimmed = searchQuery.trim()
    if (!trimmed) {
      navigate('/mandates')
      return
    }
    navigate(`/mandates?q=${encodeURIComponent(trimmed)}`)
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-border-subtle bg-bg-canvas/90 px-4 backdrop-blur-md sm:px-6">
      {/* Left: Mobile Menu Button + Global Search */}
      <div className="flex flex-1 items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-border-subtle bg-bg-card text-text-primary hover:bg-bg-secondary transition-colors lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <form onSubmit={handleSearchSubmit} className="relative flex-1 max-w-md">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-text-secondary"
          />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            aria-label="Search mandate, merchant or transaction"
            placeholder="Search mandate or merchant (press Enter)..."
            className="h-10 w-full rounded-xl border border-border-subtle bg-bg-card pl-10 pr-4 text-sm text-text-primary placeholder:text-text-secondary focus:border-accent-primary focus:outline-none transition-colors"
          />
        </form>
      </div>

      {/* Right: Theme Switcher, Notifications, Profile */}
      <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
        <div
          role="group"
          aria-label="Theme preference"
          className="inline-flex items-center rounded-xl border border-border-subtle bg-bg-card p-1"
        >
          {THEME_OPTIONS.map((option) => {
            const Icon = option.icon
            const active = preference === option.value
            return (
              <button
                key={option.value}
                type="button"
                onClick={() => setPreference(option.value)}
                aria-pressed={active}
                title={`Switch to ${option.label} theme`}
                className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? 'bg-active-nav-bg text-active-nav-text shadow-xs'
                    : 'text-text-secondary hover:text-text-primary'
                }`}
              >
                <Icon
                  className={`h-3.5 w-3.5 ${active ? 'text-accent-primary' : ''}`}
                />
                <span className="hidden sm:inline">{option.label}</span>
              </button>
            )
          })}
        </div>

        <div className="relative">
          <button
            type="button"
            aria-label="Notifications"
            aria-expanded={activeMenu === 'notifications'}
            onClick={() =>
              setActiveMenu((prev) =>
                prev === 'notifications' ? null : 'notifications',
              )
            }
            className="relative inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border-subtle bg-bg-card text-text-secondary hover:bg-bg-secondary hover:text-text-primary transition-colors"
          >
            <Bell className="h-4 w-4" />
          </button>

          {activeMenu === 'notifications' && (
            <div className="absolute right-0 mt-2 w-64 rounded-xl border border-border-subtle bg-bg-elevated p-3 text-xs text-text-secondary shadow-[var(--shadow-panel)]">
              <div className="font-semibold text-text-primary">
                Notifications
              </div>
              <p className="mt-1">
                Live notification feeds are unavailable in this prototype.
              </p>
            </div>
          )}
        </div>

        <div className="relative">
          <button
            type="button"
            aria-label="User profile menu"
            aria-expanded={activeMenu === 'profile'}
            onClick={() =>
              setActiveMenu((prev) => (prev === 'profile' ? null : 'profile'))
            }
            className="inline-flex h-10 items-center gap-2.5 rounded-xl border border-border-subtle bg-bg-card px-2.5 text-sm font-medium text-text-primary hover:bg-bg-secondary transition-colors"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-accent-primary text-xs font-bold text-text-on-accent">
              {(user?.username?.[0] ?? 'S').toUpperCase()}
            </span>
            <span className="hidden md:inline max-w-[140px] truncate text-xs font-semibold">
              {isAuthenticated && user ? `${user.username} (${user.role})` : 'Sign in (Live API)'}
            </span>
            <ChevronDown className="hidden md:inline h-4 w-4 text-text-secondary" />
          </button>

          {activeMenu === 'profile' && (
            <div className="absolute right-0 mt-2 w-72 rounded-xl border border-border-subtle bg-bg-elevated p-3.5 text-xs text-text-secondary shadow-[var(--shadow-panel)] space-y-3">
              {isAuthenticated && user ? (
                <>
                  <div>
                    <div className="font-semibold text-text-primary">
                      Signed in: {user.username}
                    </div>
                    <p className="mt-0.5">
                      Role: <span className="font-mono text-text-primary">{user.role}</span> · JWT active
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      signOut()
                      setActiveMenu(null)
                    }}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-border-subtle bg-bg-secondary px-3 py-1.5 font-semibold text-text-primary hover:bg-bg-canvas"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    <span>Sign Out</span>
                  </button>
                </>
              ) : (
                <form onSubmit={handleLoginSubmit} className="space-y-2.5">
                  <div className="font-semibold text-text-primary">
                    Backend Sign-In (`POST /auth/login`)
                  </div>
                  <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="Username (e.g. demo_user)"
                    aria-label="Backend username"
                    className="h-8 w-full rounded-lg border border-border-subtle bg-bg-secondary px-2.5 text-xs text-text-primary"
                    required
                  />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Password"
                    aria-label="Backend password"
                    className="h-8 w-full rounded-lg border border-border-subtle bg-bg-secondary px-2.5 text-xs text-text-primary"
                    required
                  />
                  {authError && (
                    <p className="text-[11px] font-medium text-status-danger">
                      {authError}
                    </p>
                  )}
                  <button
                    type="submit"
                    disabled={isAuthenticating}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-accent-primary px-3 py-1.5 font-semibold text-text-on-accent hover:opacity-90 disabled:opacity-60"
                  >
                    <LogIn className="h-3.5 w-3.5" />
                    <span>{isAuthenticating ? 'Signing in...' : 'Sign In'}</span>
                  </button>
                </form>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
