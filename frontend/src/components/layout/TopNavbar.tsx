import { Bell, ChevronDown, Menu, Monitor, Moon, Search, Sun } from 'lucide-react'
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
  const { preference, setPreference } = useTheme()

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

        <div className="relative flex-1 max-w-md">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-text-secondary"
          />
          <input
            type="search"
            aria-label="Search mandate, merchant or transaction"
            placeholder="Search mandate, merchant or transaction..."
            className="h-10 w-full rounded-xl border border-border-subtle bg-bg-card pl-10 pr-4 text-sm text-text-primary placeholder:text-text-secondary focus:border-accent-primary focus:outline-none transition-colors"
          />
        </div>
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

        <button
          type="button"
          aria-label="Notifications"
          title="Notifications (Coming soon)"
          className="relative inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border-subtle bg-bg-card text-text-secondary hover:bg-bg-secondary hover:text-text-primary transition-colors"
        >
          <Bell className="h-4 w-4" />
        </button>

        <button
          type="button"
          aria-label="User profile menu"
          className="inline-flex h-10 items-center gap-2.5 rounded-xl border border-border-subtle bg-bg-card px-2.5 text-sm font-medium text-text-primary hover:bg-bg-secondary transition-colors"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-accent-primary text-xs font-bold text-text-on-accent">
            S
          </span>
          <span className="hidden md:inline max-w-[130px] truncate">
            Sanchayan Saha
          </span>
          <ChevronDown className="hidden md:inline h-4 w-4 text-text-secondary" />
        </button>
      </div>
    </header>
  )
}
