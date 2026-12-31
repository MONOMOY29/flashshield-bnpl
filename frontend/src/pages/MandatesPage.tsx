import { useEffect, useMemo, useState } from 'react'
import {
  ArrowRight,
  Calendar,
  CreditCard,
  History,
  Info,
  Search,
  X,
} from 'lucide-react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ConsentBlockedNotice } from '../components/common/ConsentBlockedNotice'
import { RiskBadge } from '../components/common/RiskBadge'
import { useConsent } from '../context/ConsentProvider'
import { DEMO_MANDATES, getMandateDebitHistory } from '../data/demoData'
import { mapAlertLevelToLabel, type AlertLevel } from '../types/mandate'

type RiskFilter = 'all' | AlertLevel

const FILTER_OPTIONS: { value: RiskFilter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'normal', label: 'Safe' },
  { value: 'review', label: 'Suspicious' },
  { value: 'high_review', label: 'High Risk' },
]

export function MandatesPage() {
  const navigate = useNavigate()
  const { consent } = useConsent()
  const [searchParams, setSearchParams] = useSearchParams()
  const urlQuery = searchParams.get('q') ?? ''
  const [query, setQuery] = useState(urlQuery)
  const [riskFilter, setRiskFilter] = useState<RiskFilter>('all')

  useEffect(() => {
    setQuery(urlQuery)
  }, [urlQuery])

  const selectedMandateId = searchParams.get('mandate')

  const filteredMandates = useMemo(() => {
    const q = query.trim().toLowerCase()
    return DEMO_MANDATES.filter((m) => {
      const matchesRisk = riskFilter === 'all' || m.alertLevel === riskFilter
      const matchesQuery =
        q.length === 0 ||
        m.merchant.toLowerCase().includes(q) ||
        m.id.toLowerCase().includes(q) ||
        m.merchantId.toLowerCase().includes(q)
      return matchesRisk && matchesQuery
    })
  }, [query, riskFilter])

  const selectedMandate = useMemo(
    () => DEMO_MANDATES.find((m) => m.id === selectedMandateId) ?? null,
    [selectedMandateId],
  )

  const debitHistory = useMemo(
    () => (selectedMandate ? getMandateDebitHistory(selectedMandate) : []),
    [selectedMandate],
  )

  const selectMandate = (id: string) => {
    setSearchParams({ mandate: id })
  }

  const clearSelection = () => {
    setSearchParams({})
  }

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <CreditCard className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Mandate Intelligence
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Inspect recurring UPI mandates, baselines, and debit history. An anomaly is not proof of fraud.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA · {DEMO_MANDATES.length} Mandates</span>
        </span>
      </section>

      {/* Search + Risk Filter Controls */}
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-3.5 shadow-[var(--shadow-panel)]">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-secondary"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Search mandates by merchant or ID"
            placeholder="Search by merchant or mandate ID (e.g. m_501)..."
            className="h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary pl-9 pr-3 text-xs text-text-primary placeholder:text-text-secondary focus:border-accent-primary focus:outline-none sm:text-sm"
          />
        </div>

        <div
          role="group"
          aria-label="Filter by risk level"
          className="flex flex-wrap items-center gap-1.5"
        >
          {FILTER_OPTIONS.map((opt) => {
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

      {/* Main Content Grid: Table/Cards + Detail Panel */}
      <div
        className={`grid grid-cols-1 gap-4 ${
          selectedMandate ? 'xl:grid-cols-12' : ''
        }`}
      >
        {/* Table (Desktop/Tablet) & Cards (Mobile) */}
        <section
          className={`rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card shadow-[var(--shadow-panel)] overflow-hidden ${
            selectedMandate ? 'xl:col-span-7' : ''
          }`}
        >
          {filteredMandates.length === 0 ? (
            <div className="p-8 text-center">
              <p className="text-sm font-semibold text-text-primary">
                No mandates match your search or filter.
              </p>
              <button
                type="button"
                onClick={() => {
                  setQuery('')
                  setRiskFilter('all')
                }}
                className="mt-3 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-1.5 text-xs font-semibold text-text-primary hover:bg-bg-canvas"
              >
                Reset filters
              </button>
            </div>
          ) : (
            <>
              {/* Desktop Table */}
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-border-subtle bg-bg-secondary/70 text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
                      <th className="px-4 py-3">Merchant</th>
                      <th className="px-4 py-3">ID</th>
                      <th className="px-4 py-3">Amount</th>
                      <th className="px-4 py-3">Frequency</th>
                      <th className="px-4 py-3">Next Debit</th>
                      <th className="px-4 py-3">Risk</th>
                      <th className="px-4 py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border-subtle">
                    {filteredMandates.map((m) => {
                      const isSelected = m.id === selectedMandate?.id
                      return (
                        <tr
                          key={m.id}
                          onClick={() => selectMandate(m.id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected
                              ? 'bg-active-nav-bg/60'
                              : 'hover:bg-bg-secondary/60'
                          }`}
                        >
                          <td className="px-4 py-3 font-semibold text-text-primary">
                            {m.merchant}
                          </td>
                          <td className="px-4 py-3 font-mono text-xs text-text-secondary">
                            {m.id}
                          </td>
                          <td className="px-4 py-3 font-semibold text-text-primary tabular-nums">
                            ₹{m.amountInr}
                          </td>
                          <td className="px-4 py-3 text-xs text-text-secondary">
                            {m.frequency}
                          </td>
                          <td className="px-4 py-3 text-xs text-text-secondary whitespace-nowrap">
                            {m.nextDebit}
                          </td>
                          <td className="px-4 py-3">
                            <RiskBadge level={m.alertLevel} />
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation()
                                navigate(`/investigation?mandate=${m.id}`)
                              }}
                              className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-bg-secondary px-2.5 py-1 text-xs font-semibold text-accent-primary hover:bg-accent-soft transition-colors"
                            >
                              <span>Investigate</span>
                              <ArrowRight className="h-3 w-3" />
                            </button>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>

              {/* Mobile Cards */}
              <div className="divide-y divide-border-subtle md:hidden">
                {filteredMandates.map((m) => {
                  const isSelected = m.id === selectedMandate?.id
                  return (
                    <div
                      key={m.id}
                      onClick={() => selectMandate(m.id)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault()
                          selectMandate(m.id)
                        }
                      }}
                      className={`p-4 transition-colors ${
                        isSelected ? 'bg-active-nav-bg/50' : 'hover:bg-bg-secondary/50'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-sm font-bold text-text-primary">
                            {m.merchant}
                          </div>
                          <div className="font-mono text-xs text-text-secondary">
                            {m.id} · {m.frequency}
                          </div>
                        </div>
                        <RiskBadge level={m.alertLevel} />
                      </div>

                      <div className="mt-3 flex items-center justify-between gap-2 text-xs">
                        <div>
                          <span className="text-base font-bold text-text-primary tabular-nums">
                            ₹{m.amountInr}
                          </span>
                          <span className="ml-2 text-text-secondary">
                            Next: {m.nextDebit}
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation()
                            navigate(`/investigation?mandate=${m.id}`)
                          }}
                          className="inline-flex items-center gap-1 rounded-lg bg-accent-primary px-2.5 py-1 text-xs font-semibold text-text-on-accent"
                        >
                          <span>Investigate</span>
                          <ArrowRight className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                  )
                })}
              </div>
            </>
          )}
        </section>

        {/* Detail & Debit History Panel */}
        {selectedMandate && (
          <aside
            aria-label="Selected mandate details"
            className="xl:col-span-5 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4 self-start"
          >
            <div className="flex items-start justify-between gap-3 border-b border-border-subtle pb-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-bold text-text-primary">
                    {selectedMandate.merchant}
                  </h2>
                  <RiskBadge level={selectedMandate.alertLevel} />
                </div>
                <p className="mt-0.5 font-mono text-xs text-text-secondary">
                  {selectedMandate.id} · {selectedMandate.merchantId}
                </p>
              </div>

              <button
                type="button"
                onClick={clearSelection}
                aria-label="Close mandate details"
                className="rounded-lg p-1 text-text-secondary hover:bg-bg-secondary hover:text-text-primary"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Expected vs Unusual vs Missing */}
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
                  Expected Baseline
                </div>
                <div className="mt-1 text-sm font-bold text-text-primary tabular-nums">
                  ₹{selectedMandate.baselineInr} / {selectedMandate.frequency}
                </div>
                <div className="mt-0.5 text-xs text-text-secondary">
                  Age: {selectedMandate.mandateAgeDays} days · Status: {selectedMandate.status}
                </div>
              </div>

              <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
                  Latest Pattern
                </div>
                <div className="mt-1 text-sm font-bold text-text-primary tabular-nums">
                  ₹{selectedMandate.amountInr} ({mapAlertLevelToLabel(selectedMandate.alertLevel)})
                </div>
                <div className="mt-0.5 flex items-center gap-1 text-xs text-text-secondary">
                  <Calendar className="h-3 w-3" />
                  <span>Next: {selectedMandate.nextDebit}</span>
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-border-subtle bg-bg-secondary/40 p-3 text-xs text-text-secondary flex items-start gap-2">
              <Info className="h-4 w-4 shrink-0 text-accent-primary mt-0.5" />
              <span>
                Live NPCI/bank mandate status is unavailable in this prototype; values shown are from the synthetic DEMO DATA set.
              </span>
            </div>

            {/* Debit History */}
            <div>
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-text-primary">
                <History className="h-3.5 w-3.5 text-accent-primary" />
                <span>Debit History</span>
              </div>
              {!consent.trace ? (
                <div className="mt-2">
                  <ConsentBlockedNotice message="Debit history tracing (trace) is turned off." />
                </div>
              ) : (
                <ul className="mt-2 space-y-2">
                  {debitHistory.map((entry) => (
                    <li
                      key={entry.id}
                      className="flex items-start justify-between gap-3 rounded-xl border border-border-subtle bg-bg-secondary/50 px-3 py-2.5 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-text-primary">
                          ₹{entry.amountInr}{' '}
                          <span className="font-normal text-text-secondary">
                            · {entry.date}
                          </span>
                        </div>
                        <p className="mt-0.5 text-text-secondary">{entry.note}</p>
                      </div>
                      <span
                        className="shrink-0 rounded-full border border-border-subtle bg-bg-card px-2 py-0.5 text-[11px] font-semibold"
                        style={{
                          color:
                            entry.status === 'Settled'
                              ? 'var(--color-status-success)'
                              : 'var(--color-status-warning)',
                        }}
                      >
                        {entry.status}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="pt-1">
              <button
                type="button"
                onClick={() =>
                  navigate(`/investigation?mandate=${selectedMandate.id}`)
                }
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-accent-primary px-4 py-2.5 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90"
              >
                <span>Open Risk Investigation</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </aside>
        )}
      </div>
    </div>
  )
}
