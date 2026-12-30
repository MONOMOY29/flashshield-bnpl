import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react'
import { mapAlertLevelToLabel, type AlertLevel } from '../../types/mandate'

interface RiskBadgeProps {
  level: AlertLevel
  labelOverride?: string
}

const BADGE_STYLES: Record<
  AlertLevel,
  { colorVar: string; icon: typeof CheckCircle2 }
> = {
  normal: {
    colorVar: 'var(--color-status-success)',
    icon: CheckCircle2,
  },
  review: {
    colorVar: 'var(--color-status-warning)',
    icon: AlertTriangle,
  },
  high_review: {
    colorVar: 'var(--color-status-danger)',
    icon: ShieldAlert,
  },
}

export function RiskBadge({ level, labelOverride }: RiskBadgeProps) {
  const { colorVar, icon: Icon } = BADGE_STYLES[level]
  const label = labelOverride ?? mapAlertLevelToLabel(level)

  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap"
      style={{
        color: colorVar,
        backgroundColor: `color-mix(in srgb, ${colorVar} 14%, transparent)`,
        borderColor: `color-mix(in srgb, ${colorVar} 30%, transparent)`,
      }}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{label}</span>
    </span>
  )
}
