import { useState, type FormEvent } from 'react'
import {
  Info,
  KeyRound,
  LogOut,
  Monitor,
  Moon,
  RotateCcw,
  Settings,
  Shield,
  Sun,
  User,
} from 'lucide-react'
import { useAuth } from '../context/AuthProvider'
import { useConsent, type ConsentSettings } from '../context/ConsentProvider'
import { useTheme } from '../context/ThemeProvider'
import { login } from '../services/api'
import type { ThemePreference } from '../types/theme'

const THEME_CHOICES: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
]

const CONSENT_ITEMS: {
  key: keyof ConsentSettings
  title: string
  description: string
}[] = [
  {
    key: 'trace',
    title: 'Trace (`trace`)',
    description:
      'Allow tracing recurring debit baselines and timeline events for anomaly review.',
  },
  {
    key: 'share',
    title: 'Share (`share`)',
    description:
      'Allow preparing human-approved evidence packets for Recovery Ring triage.',
  },
  {
    key: 'link',
    title: 'Link (`link`)',
    description:
      'Allow checking shared downstream payee identifiers across synthetic cases.',
  },
]

export function SettingsPage() {
  const { preference, setPreference } = useTheme()
  const { consent, toggleConsent, resetDemoState } = useConsent()
  const { accessToken, username: signedInUser, setSession, clearSession } =
    useAuth()

  const [resetMessage, setResetMessage] = useState<string | null>(null)
  const [loginUsername, setLoginUsername] = useState('')
  const [loginPassword, setLoginPassword] = useState('')
  const [isLoggingIn, setIsLoggingIn] = useState(false)
  const [loginError, setLoginError] = useState<string | null>(null)
  const [loginSuccess, setLoginSuccess] = useState<string | null>(null)

  const handleLoginSubmit = async (event: FormEvent) => {
    event.preventDefault()
    const trimmedUser = loginUsername.trim()
    if (!trimmedUser || !loginPassword) {
      setLoginError('Enter both username and password.')
      return
    }

    setIsLoggingIn(true)
    setLoginError(null)
    setLoginSuccess(null)

    try {
      const response = await login({
        username: trimmedUser,
        password: loginPassword,
      })
      setSession(response.access_token, trimmedUser)
      setLoginPassword('')
      setLoginSuccess('Signed in. Access token stored in memory only.')
    } catch (err: unknown) {
      setLoginError(
        err instanceof Error
          ? err.message
          : 'Unable to reach backend /auth/login.',
      )
    } finally {
      setIsLoggingIn(false)
    }
  }

  const handleToggleConsent = (key: keyof ConsentSettings) => {
    setResetMessage(null)
    toggleConsent(key)
  }

  const handleResetDemoData = () => {
    resetDemoState()
    setResetMessage(
      'Demo approval history cleared and consent switches reset to contract defaults.',
    )
  }

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <Settings className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Settings
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Appearance, consent controls, demo reset, and prototype disclosures.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA</span>
        </span>
      </section>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Appearance / Theme */}
        <section className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-3">
          <h2 className="text-base font-bold text-text-primary">Appearance</h2>
          <p className="text-xs text-text-secondary">
            Choose Light, Dark, or System theme. Your selection is saved in this browser.
          </p>

          <div className="grid grid-cols-3 gap-2.5 pt-1">
            {THEME_CHOICES.map((opt) => {
              const Icon = opt.icon
              const active = preference === opt.value
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setPreference(opt.value)}
                  aria-pressed={active}
                  className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold transition-colors ${
                    active
                      ? 'border-accent-primary bg-active-nav-bg text-active-nav-text'
                      : 'border-border-subtle bg-bg-secondary text-text-secondary hover:text-text-primary'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{opt.label}</span>
                </button>
              )
            })}
          </div>
        </section>

        {/* Backend Login & Demo Profile */}
        <section className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-accent-primary" />
              <h2 className="text-base font-bold text-text-primary">
                Backend Login
              </h2>
            </div>
            <span className="text-[11px] font-semibold text-text-secondary">
              {accessToken ? 'Token in memory' : 'Not signed in'}
            </span>
          </div>

          {accessToken ? (
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-3 rounded-xl border border-border-subtle bg-bg-secondary/60 p-3.5">
                <div className="flex items-center gap-3 min-w-0">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-accent-primary text-xs font-bold text-text-on-accent">
                    <User className="h-4 w-4" />
                  </span>
                  <div className="min-w-0 text-xs">
                    <div className="truncate font-bold text-text-primary">
                      {signedInUser}
                    </div>
                    <div className="text-text-secondary">
                      Access token kept in memory only
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    clearSession()
                    setLoginSuccess(null)
                    setLoginError(null)
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-card px-3 py-1.5 text-xs font-semibold text-text-primary hover:bg-bg-canvas transition-colors"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  <span>Sign Out</span>
                </button>
              </div>
              {loginSuccess && (
                <p className="text-xs font-medium text-status-success">
                  {loginSuccess}
                </p>
              )}
            </div>
          ) : (
            <form onSubmit={handleLoginSubmit} className="space-y-2.5">
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="login-username"
                    className="block text-[11px] font-semibold text-text-secondary"
                  >
                    Username
                  </label>
                  <input
                    id="login-username"
                    type="text"
                    autoComplete="username"
                    value={loginUsername}
                    onChange={(e) => setLoginUsername(e.target.value)}
                    placeholder="Enter username"
                    className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-xs text-text-primary placeholder:text-text-secondary focus:border-accent-primary focus:outline-none"
                  />
                </div>
                <div>
                  <label
                    htmlFor="login-password"
                    className="block text-[11px] font-semibold text-text-secondary"
                  >
                    Password
                  </label>
                  <input
                    id="login-password"
                    type="password"
                    autoComplete="current-password"
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    placeholder="Enter password"
                    className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-xs text-text-primary placeholder:text-text-secondary focus:border-accent-primary focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                <button
                  type="submit"
                  disabled={isLoggingIn}
                  className="rounded-xl bg-accent-primary px-4 py-2 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90 disabled:opacity-60"
                >
                  {isLoggingIn ? 'Signing in...' : 'Sign In'}
                </button>
                <span className="text-[11px] text-text-secondary">
                  Calls <code className="font-mono">POST /auth/login</code>; never saved to disk.
                </span>
              </div>

              {loginError && (
                <p className="text-xs font-medium text-status-danger">
                  {loginError}
                </p>
              )}
            </form>
          )}
        </section>

        {/* Consent Switches (trace / share / link) */}
        <section className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-3">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-accent-primary" />
            <h2 className="text-base font-bold text-text-primary">
              Consent Controls
            </h2>
          </div>
          <p className="text-xs text-text-secondary">
            Saved locally in your browser matching the <code className="font-mono text-text-primary">trace</code> / <code className="font-mono text-text-primary">share</code> / <code className="font-mono text-text-primary">link</code> flags in <code className="font-mono text-text-primary">contract.md</code>.
          </p>

          <ul className="space-y-2.5 pt-1">
            {CONSENT_ITEMS.map((item) => {
              const enabled = consent[item.key]
              return (
                <li
                  key={item.key}
                  className="flex items-center justify-between gap-3 rounded-xl border border-border-subtle bg-bg-secondary/60 p-3"
                >
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-text-primary">
                      {item.title}
                    </div>
                    <p className="mt-0.5 text-xs text-text-secondary">
                      {item.description}
                    </p>
                  </div>

                  <button
                    type="button"
                    role="switch"
                    aria-checked={enabled}
                    aria-label={item.title}
                    onClick={() => handleToggleConsent(item.key)}
                    className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border border-border-subtle transition-colors ${
                      enabled ? 'bg-accent-primary' : 'bg-bg-card'
                    }`}
                  >
                    <span
                      className={`inline-block h-4 w-4 transform rounded-full bg-text-on-accent transition-transform ${
                        enabled ? 'translate-x-5' : 'translate-x-1 bg-text-secondary'
                      }`}
                    />
                  </button>
                </li>
              )
            })}
          </ul>
        </section>

        {/* Reset Demo Data & Privacy / About */}
        <section className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4">
          <div className="space-y-2">
            <h2 className="text-base font-bold text-text-primary">
              Demo Data Controls
            </h2>
            <p className="text-xs text-text-secondary">
              Clear local Approval Centre audit entries and restore default consent switches.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={handleResetDemoData}
                className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-xs font-semibold text-text-primary hover:bg-bg-canvas transition-colors"
              >
                <RotateCcw className="h-3.5 w-3.5 text-accent-primary" />
                <span>Reset Demo Data</span>
              </button>
              {resetMessage && (
                <span className="text-xs font-medium text-status-success">
                  {resetMessage}
                </span>
              )}
            </div>
          </div>

          <div className="border-t border-border-subtle pt-4 space-y-2 text-xs text-text-secondary">
            <div className="flex items-center gap-2 font-bold text-text-primary">
              <Info className="h-4 w-4 text-accent-primary" />
              <span>Privacy & About</span>
            </div>
            <p>
              <strong className="text-text-primary">Mandate Intelligence + Recovery</strong> is a frontend prototype for UPI recurring-mandate review (<strong className="text-text-primary">Detect · Investigate · Recover</strong>). All 20 mandates, scenarios A–E, and debit histories are synthetic <strong className="text-text-primary">DEMO DATA</strong>. No UPI PINs, bank passwords, or real financial credentials are collected.
            </p>
            <p>
              <strong className="text-text-primary">Unconnected Integrations:</strong> The FastAPI risk API (<code className="font-mono">http://localhost:8000</code>), <code className="font-mono">samirkshaw/recovery-ring</code> MCP tools, live NPCI/UPI mandate registries, and bank debit-blocking or UTR verification APIs are not connected in this prototype.
            </p>
          </div>
        </section>
      </div>
    </div>
  )
}
