import { ArrowRight, Zap } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useConsent } from '../../context/ConsentProvider'
import type { ActivityEvent, AlertLevel } from '../../types/mandate'
import { ConsentBlockedNotice } from '../common/ConsentBlockedNotice'
import { RiskBadge } from '../common/RiskBadge'

interface ActivityTimelineProps {
  events: ActivityEvent[]
}

const DOT_VAR: Record<AlertLevel, string> = {
  normal: 'var(--color-status-success)',
  review: 'var(--color-status-warning)',
  high_review: 'var(--color-status-danger)',
}

export function ActivityTimeline({ events }: ActivityTimelineProps) {
  const navigate = useNavigate()
  const { consent } = useConsent()

  return (
    <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)]">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Zap className="h-4 w-4 text-accent-primary" aria-hidden="true" />
          <h2 className="text-sm font-bold text-text-primary sm:text-base">
            Recent Activity
          </h2>
        </div>

        <button
          type="button"
          onClick={() => navigate('/timeline')}
          className="inline-flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
        >
          <span>View All</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="relative mt-3 space-y-2">
        {!consent.trace ? (
          <ConsentBlockedNotice message="Timeline event tracing (trace) is turned off." />
        ) : (
          events.map((event) => (
            <button
              key={event.id}
              type="button"
              onClick={() => navigate(`/investigation?mandate=${event.mandateId}`)}
              className="flex w-full items-start justify-between gap-3 rounded-xl border border-border-subtle bg-bg-secondary/50 px-3 py-2 text-left transition-colors hover:bg-bg-secondary"
            >
              <div className="flex items-start gap-2.5 min-w-0">
                <span
                  aria-hidden="true"
                  className="mt-1.5 h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: DOT_VAR[event.alertLevel] }}
                />
                <div className="min-w-0">
                  <p className="text-xs font-medium leading-snug text-text-primary break-words sm:text-sm">
                    {event.summary}
                  </p>
                  <p className="mt-0.5 text-[11px] text-text-secondary">
                    {event.merchant} ·{' '}
                    <span className="font-mono">{event.mandateId}</span> ·{' '}
                    {event.timestamp}
                  </p>
                </div>
              </div>

              <div className="shrink-0 pt-0.5">
                <RiskBadge level={event.alertLevel} />
              </div>
            </button>
          ))
        )}
      </div>
    </div>
  )
}
