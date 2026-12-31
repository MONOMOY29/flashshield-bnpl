import { useMemo, useState } from 'react'
import {
  ArrowRight,
  Calendar,
  ChevronDown,
  ChevronUp,
  Clock,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { ConsentBlockedNotice } from '../components/common/ConsentBlockedNotice'
import { RiskBadge } from '../components/common/RiskBadge'
import { useConsent } from '../context/ConsentProvider'
import { DEMO_MANDATES, getTimelineEvents } from '../data/demoData'
import type { AlertLevel } from '../types/mandate'

type RiskFilter = 'all' | AlertLevel

const RISK_OPTIONS: { value: RiskFilter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'normal', label: 'Safe' },
  { value: 'review', label: 'Suspicious' },
  { value: 'high_review', label: 'High Risk' },
]

export function TimelinePage() {
  const navigate = useNavigate()
  const { consent } = useConsent()
  const allEvents = useMemo(() => getTimelineEvents(), [])
  const merchants = useMemo(
    () => Array.from(new Set(DEMO_MANDATES.map((m) => m.merchant))).sort(),
    [],
  )

  const [selectedMerchant, setSelectedMerchant] = useState<string>('all')
  const [riskFilter, setRiskFilter] = useState<RiskFilter>('all')
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({})

  const filteredEvents = useMemo(() => {
    return allEvents.filter((event) => {
      const matchesMerchant =
        selectedMerchant === 'all' || event.merchant === selectedMerchant
      const matchesRisk =
        riskFilter === 'all' || event.alertLevel === riskFilter
      return matchesMerchant && matchesRisk
    })
  }, [allEvents, selectedMerchant, riskFilter])

  const toggleExpand = (id: string) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }))
  }

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <Clock className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Transaction Timeline
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Chronological events derived from the demo mandate dataset. An anomaly is not proof of fraud.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA · {filteredEvents.length} Events</span>
        </span>
      </section>

      {/* Filters */}
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-3.5 shadow-[var(--shadow-panel)]">
        <div className="flex items-center gap-2">
          <label
            htmlFor="timeline-merchant-filter"
            className="text-xs font-medium text-text-secondary"
          >
            Merchant:
          </label>
          <select
            id="timeline-merchant-filter"
            value={selectedMerchant}
            onChange={(e) => setSelectedMerchant(e.target.value)}
            className="h-9 rounded-xl border border-border-subtle bg-bg-secondary px-3 text-xs font-medium text-text-primary focus:border-accent-primary focus:outline-none"
          >
            <option value="all">All Merchants ({merchants.length})</option>
            {merchants.map((merchant) => (
              <option key={merchant} value={merchant}>
                {merchant}
              </option>
            ))}
          </select>
        </div>

        <div
          role="group"
          aria-label="Filter timeline by risk level"
          className="flex flex-wrap items-center gap-1.5"
        >
          {RISK_OPTIONS.map((opt) => {
            const active = riskFilter === opt.value
            return (
              <button
                key={opt.value}
                type="button"
                onClick={() => setRiskFilter(opt.value)}
                aria-pressed={active}
                className={`rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? 'border-accent-primary bg-active-nav-bg text-active-nav-text'
                    : 'border-border-subtle bg-bg-secondary text-text-secondary hover:text-text-primary'
                }`}
              >
                {opt.label}
              </button>
            )
          })}
        </div>
      </section>

      {/* Chronological Timeline List */}
      <section className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)]">
        {!consent.trace ? (
          <ConsentBlockedNotice message="Timeline event tracing (trace) is turned off." />
        ) : filteredEvents.length === 0 ? (
          <div className="p-6 text-center">
            <p className="text-sm font-semibold text-text-primary">
              No timeline events match the selected filters.
            </p>
            <button
              type="button"
              onClick={() => {
                setSelectedMerchant('all')
                setRiskFilter('all')
              }}
              className="mt-3 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-1.5 text-xs font-semibold text-text-primary hover:bg-bg-canvas"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <ul className="space-y-2.5">
            {filteredEvents.map((event) => {
              const isExpanded = Boolean(expandedIds[event.id])
              return (
                <li
                  key={event.id}
                  className="rounded-xl border border-border-subtle bg-bg-secondary/50 transition-colors"
                >
                  <button
                    type="button"
                    onClick={() => toggleExpand(event.id)}
                    aria-expanded={isExpanded}
                    className="flex w-full flex-wrap items-start justify-between gap-3 p-3.5 text-left hover:bg-bg-secondary/80 rounded-xl transition-colors"
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="inline-flex items-center gap-1 font-medium text-text-secondary">
                          <Calendar className="h-3.5 w-3.5" />
                          {event.date}
                        </span>
                        <span className="rounded-md border border-border-subtle bg-bg-card px-2 py-0.5 text-[11px] font-semibold text-text-primary">
                          {event.type}
                        </span>
                        <span className="font-semibold text-text-primary">
                          {event.merchant}
                        </span>
                        <span className="font-mono text-text-secondary">
                          {event.mandateId}
                        </span>
                        {typeof event.amountInr === 'number' && (
                          <span className="font-bold text-text-primary tabular-nums">
                            ₹{event.amountInr}
                          </span>
                        )}
                      </div>

                      <p className="text-sm font-medium leading-snug text-text-primary">
                        {event.summary}
                      </p>
                    </div>

                    <div className="flex items-center gap-2.5 shrink-0">
                      <RiskBadge level={event.alertLevel} />
                      <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg border border-border-subtle bg-bg-card text-text-secondary">
                        {isExpanded ? (
                          <ChevronUp className="h-4 w-4" />
                        ) : (
                          <ChevronDown className="h-4 w-4" />
                        )}
                      </span>
                    </div>
                  </button>

                  {isExpanded && (
                    <div className="border-t border-border-subtle bg-bg-card/60 px-4 py-3 text-xs space-y-2.5 rounded-b-xl">
                      <p className="leading-relaxed text-text-secondary">
                        {event.details}
                      </p>
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() =>
                            navigate(`/investigation?mandate=${event.mandateId}`)
                          }
                          className="inline-flex items-center gap-1 rounded-lg bg-accent-primary px-3 py-1.5 font-semibold text-text-on-accent transition-opacity hover:opacity-90"
                        >
                          <span>Open Risk Investigation</span>
                          <ArrowRight className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            navigate(`/mandates?mandate=${event.mandateId}`)
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-bg-secondary px-3 py-1.5 font-semibold text-text-primary hover:bg-bg-canvas transition-colors"
                        >
                          <span>View Mandate</span>
                        </button>
                      </div>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </section>
    </div>
  )
}
