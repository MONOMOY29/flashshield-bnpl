import { useEffect } from 'react'
import { NavLink } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Shield, ShieldCheck, X } from 'lucide-react'
import { NAV_ITEMS } from '../../config/navigation'

interface AppSidebarProps {
  collapsed: boolean
  onToggleCollapse: () => void
  mobileOpen: boolean
  onCloseMobile: () => void
}

export function AppSidebar({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}: AppSidebarProps) {
  useEffect(() => {
    if (!mobileOpen) return
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onCloseMobile()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [mobileOpen, onCloseMobile])

  const renderBrand = (isCollapsed: boolean) => (
    <div
      className={`flex items-center gap-3 px-4 pt-5 pb-4 ${
        isCollapsed ? 'justify-center px-2' : 'justify-between'
      }`}
    >
      <NavLink
        to="/"
        onClick={onCloseMobile}
        className="flex items-center gap-3 min-w-0 rounded-lg"
      >
        <div className="relative flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-accent-primary text-text-on-accent shadow-sm">
          <Shield className="h-6 w-6" strokeWidth={2} />
          <span
            aria-hidden="true"
            className="absolute text-[11px] font-bold leading-none"
          >
            ₹
          </span>
        </div>
        {!isCollapsed && (
          <div className="min-w-0 leading-tight">
            <div className="truncate text-[15px] font-bold tracking-tight text-text-primary">
              Mandate
            </div>
            <div className="truncate text-[13px] font-semibold text-text-primary">
              Intelligence
            </div>
            <div className="truncate text-[12px] font-semibold text-accent-primary">
              + Recovery
            </div>
          </div>
        )}
      </NavLink>

      <button
        type="button"
        onClick={onCloseMobile}
        aria-label="Close navigation menu"
        className="lg:hidden rounded-lg p-1.5 text-text-secondary hover:bg-bg-secondary hover:text-text-primary transition-colors"
      >
        <X className="h-5 w-5" />
      </button>
    </div>
  )

  const renderNav = (isCollapsed: boolean) => (
    <nav aria-label="Primary navigation" className="flex-1 space-y-1 px-3 py-2 overflow-y-auto">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon
        return (
          <NavLink
            key={item.id}
            to={item.path}
            end={item.path === '/'}
            onClick={onCloseMobile}
            title={isCollapsed ? item.label : undefined}
            className={({ isActive }) =>
              [
                'group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all',
                isCollapsed ? 'justify-center px-2' : '',
                isActive
                  ? 'bg-active-nav-bg text-active-nav-text border border-border-subtle shadow-[var(--shadow-glow)]'
                  : 'text-text-secondary hover:bg-bg-secondary hover:text-text-primary border border-transparent',
              ].join(' ')
            }
          >
            {({ isActive }) => (
              <>
                <Icon
                  className={`h-[18px] w-[18px] shrink-0 transition-colors ${
                    isActive
                      ? 'text-active-nav-icon'
                      : 'text-text-secondary group-hover:text-text-primary'
                  }`}
                  strokeWidth={1.9}
                />
                {!isCollapsed && <span className="truncate">{item.label}</span>}
              </>
            )}
          </NavLink>
        )
      })}
    </nav>
  )

  const renderFooterCard = (isCollapsed: boolean) => {
    if (isCollapsed) return null
    return (
      <div className="p-3">
        <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 text-center shadow-[var(--shadow-panel)]">
          <div className="mx-auto mb-2.5 flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent-primary">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <p className="text-xs font-semibold leading-snug text-text-primary">
            Your Financial Security.
            <br />
            Our Priority.
          </p>
          <p className="mt-1.5 text-[11px] font-medium text-text-secondary">
            Detect · Investigate · Recover
          </p>
        </div>
      </div>
    )
  }

  return (
    <>
      {/* Desktop & Tablet Sidebar */}
      <aside
        className={`hidden lg:flex lg:flex-col lg:sticky lg:top-0 lg:h-screen shrink-0 bg-bg-sidebar border-r border-border-subtle transition-[width] duration-200 ${
          collapsed ? 'w-[76px]' : 'w-[260px]'
        }`}
      >
        {renderBrand(collapsed)}
        {renderNav(collapsed)}
        {renderFooterCard(collapsed)}

        <div className="border-t border-border-subtle p-2.5 flex justify-end">
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="flex w-full items-center justify-center gap-2 rounded-lg px-2 py-1.5 text-xs font-medium text-text-secondary hover:bg-bg-secondary hover:text-text-primary transition-colors"
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <>
                <ChevronLeft className="h-4 w-4" />
                <span>Collapse</span>
              </>
            )}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer Backdrop */}
      {mobileOpen && (
        <div
          aria-hidden="true"
          onClick={onCloseMobile}
          className="fixed inset-0 z-40 bg-overlay-backdrop backdrop-blur-[1px] lg:hidden"
        />
      )}

      {/* Mobile Slide-Out Drawer */}
      <aside
        aria-label="Mobile navigation"
        className={`fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col bg-bg-sidebar border-r border-border-subtle shadow-xl transition-transform duration-200 lg:hidden ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {renderBrand(false)}
        {renderNav(false)}
        {renderFooterCard(false)}
      </aside>
    </>
  )
}
