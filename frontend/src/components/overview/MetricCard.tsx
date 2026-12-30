import type { LucideIcon } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

export type MetricTone = 'blue' | 'danger' | 'success' | 'warning'

interface MetricCardProps {
  title: string
  value: number
  badgeText: string
  tone: MetricTone
  icon: LucideIcon
  to: string
}

const TONE_VAR: Record<MetricTone, string> = {
  blue: 'var(--color-accent-secondary)',
  danger: 'var(--color-status-danger)',
  success: 'var(--color-status-success)',
  warning: 'var(--color-status-warning)',
}

export function MetricCard({
  title,
  value,
  badgeText,
  tone,
  icon: Icon,
  to,
}: MetricCardProps) {
  const navigate = useNavigate()
  const colorVar = TONE_VAR[tone]

  return (
    <button
      type="button"
      onClick={() => navigate(to)}
      className="group relative flex flex-col justify-between overflow-hidden rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 text-left shadow-[var(--shadow-panel)] transition-all hover:-translate-y-0.5 hover:border-accent-primary/50"
    >
      <div className="flex items-start justify-between gap-2">
        <div
          className="flex h-9 w-9 items-center justify-center rounded-xl"
          style={{
            backgroundColor: `color-mix(in srgb, ${colorVar} 16%, transparent)`,
            color: colorVar,
          }}
        >
          <Icon className="h-4 w-4" strokeWidth={2} />
        </div>

        <span
          className="inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold"
          style={{
            color: colorVar,
            backgroundColor: `color-mix(in srgb, ${colorVar} 14%, transparent)`,
          }}
        >
          {badgeText}
        </span>
      </div>

      <div className="mt-3">
        <div className="text-2xl font-bold tracking-tight text-text-primary tabular-nums">
          {value}
        </div>
        <div className="mt-0.5 text-xs font-medium text-text-secondary group-hover:text-text-primary transition-colors">
          {title}
        </div>
      </div>
    </button>
  )
}
