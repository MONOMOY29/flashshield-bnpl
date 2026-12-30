import { ArrowRight, CreditCard, ShieldAlert } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import type { DemoMandate } from '../../types/mandate'
import { RiskBadge } from '../common/RiskBadge'

interface MandatePreviewCardProps {
  mandate: DemoMandate
}

export function MandatePreviewCard({ mandate }: MandatePreviewCardProps) {
  const navigate = useNavigate()

  return (
    <div className="flex flex-col justify-between rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)]">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <CreditCard className="h-4 w-4 text-accent-primary" aria-hidden="true" />
          <h2 className="text-sm font-bold text-text-primary sm:text-base">
            Mandate Intelligence
          </h2>
        </div>
        <button
          type="button"
          onClick={() => navigate(`/mandates?mandate=${mandate.id}`)}
          className="inline-flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
        >
          <span>View Details</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-[1fr_auto] sm:items-center">
        <div className="rounded-2xl border border-border-subtle bg-bg-secondary/60 p-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-accent-soft text-sm font-bold text-accent-primary">
                {mandate.merchant.charAt(0)}
              </div>
              <div className="min-w-0">
                <div className="truncate text-sm font-bold text-text-primary">
                  {mandate.merchant}
                </div>
                <div className="font-mono text-xs text-text-secondary">
                  Mandate ID: {mandate.id}
                </div>
              </div>
            </div>

            <span className="rounded-full border border-border-subtle bg-bg-card px-2.5 py-0.5 text-[11px] font-semibold text-text-secondary">
              {mandate.status}
            </span>
          </div>

          <div className="mt-4 flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <span className="text-2xl font-bold text-text-primary tabular-nums">
                ₹{mandate.amountInr}
              </span>
              <span className="ml-1 text-xs text-text-secondary">
                / {mandate.frequency.toLowerCase()}
              </span>
            </div>
            <div className="text-xs text-text-secondary">
              Next Debit: <span className="font-medium text-text-primary">{mandate.nextDebit}</span>
            </div>
          </div>
        </div>

        <div className="flex flex-col justify-between gap-3 rounded-2xl border border-border-subtle bg-bg-secondary/60 p-4 sm:min-w-[175px]">
          <div>
            <div className="flex items-center gap-1.5 text-xs font-medium text-text-secondary">
              <ShieldAlert className="h-3.5 w-3.5 text-status-danger" />
              <span>Risk Level</span>
            </div>
            <div className="mt-2">
              <RiskBadge level={mandate.alertLevel} />
            </div>
          </div>

          <button
            type="button"
            onClick={() => navigate(`/investigation?mandate=${mandate.id}`)}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-accent-primary px-3.5 py-2 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90"
          >
            <span>Investigate Mandate</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  )
}
