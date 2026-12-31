import { useMemo, useState } from 'react'
import {
  ArrowRight,
  CheckSquare,
  Info,
  ShieldCheck,
  Square,
} from 'lucide-react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ConsentBlockedNotice } from '../components/common/ConsentBlockedNotice'
import { RiskBadge } from '../components/common/RiskBadge'
import { useConsent } from '../context/ConsentProvider'
import {
  getRecoveryEligibleCases,
  type RecoveryChecklistItem,
} from '../data/demoData'

const PROVENANCE_COLOR: Record<RecoveryChecklistItem['provenance'], string> = {
  Verified: 'var(--color-status-success)',
  Inferred: 'var(--color-status-warning)',
  Synthetic: 'var(--color-accent-secondary)',
  Unavailable: 'var(--color-text-secondary)',
}

export function RecoveryPage() {
  const navigate = useNavigate()
  const { consent } = useConsent()
  const [searchParams] = useSearchParams()
  const eligibleCases = useMemo(() => getRecoveryEligibleCases(), [])

  const requestedMandate = searchParams.get('mandate')
  const selectedCase =
    eligibleCases.find((c) => c.mandate.id === requestedMandate) ??
    eligibleCases[0]

  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({})
  const [packetNotice, setPacketNotice] = useState<string | null>(null)

  const toggleItem = (item: RecoveryChecklistItem) => {
    if (item.provenance === 'Unavailable') return
    setCheckedItems((prev) => ({ ...prev, [item.id]: !prev[item.id] }))
  }

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <ShieldCheck className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Recovery Ring
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Demo evidence packet workspace for Recovery Ring eligible cases.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA · {eligibleCases.length} Eligible Case</span>
        </span>
      </section>

      {/* Prototype Non-Integration Disclosure */}
      <section className="flex items-start gap-2.5 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-3.5 text-xs text-text-secondary shadow-[var(--shadow-panel)]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-accent-primary" />
        <p>
          <strong className="text-text-primary">Demo Only:</strong> Live Recovery Ring integration, bank UTR verification, and NPCI complaint submission are not connected in this frontend prototype. Values shown below are synthetic DEMO DATA.
        </p>
      </section>

      {!consent.link ? (
        <ConsentBlockedNotice message="Linked-payee correlation (link) is turned off. Linked Recovery Ring cases are hidden." />
      ) : selectedCase ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          {/* Case Summary */}
          <section className="lg:col-span-5 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4 self-start">
            <div className="flex items-start justify-between gap-2 border-b border-border-subtle pb-3">
              <div>
                <span className="font-mono text-xs font-bold text-accent-primary">
                  {selectedCase.caseId}
                </span>
                <h2 className="text-base font-bold text-text-primary">
                  {selectedCase.mandate.merchant}
                </h2>
                <p className="font-mono text-xs text-text-secondary">
                  {selectedCase.mandate.id} · ₹{selectedCase.mandate.amountInr}{' '}
                  ({selectedCase.mandate.frequency})
                </p>
              </div>
              <RiskBadge level={selectedCase.analysis.alert_level} />
            </div>

            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3 text-xs space-y-1.5">
              <div className="font-semibold text-text-primary">
                Case Summary
              </div>
              <p className="text-text-secondary leading-relaxed">
                {selectedCase.analysis.reason_codes[0]}.
              </p>
              <p className="text-text-secondary leading-relaxed">
                Counter-evidence: {selectedCase.analysis.counter_evidence[0]}.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
                <div className="text-text-secondary">Risk Score</div>
                <div className="mt-0.5 text-base font-bold text-text-primary tabular-nums">
                  {selectedCase.analysis.risk_score.toFixed(2)}
                </div>
              </div>
              <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
                <div className="text-text-secondary">Confidence</div>
                <div className="mt-0.5 text-base font-bold text-text-primary tabular-nums">
                  {Math.round(selectedCase.analysis.confidence * 100)}%
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() =>
                  navigate(
                    `/investigation?mandate=${selectedCase.mandate.id}`,
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-xs font-semibold text-text-primary hover:bg-bg-canvas transition-colors"
              >
                <span>Open Risk Investigation</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => navigate('/approvals')}
                className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-2 text-xs font-semibold text-accent-primary hover:bg-bg-canvas transition-colors"
              >
                <span>Approval Centre</span>
              </button>
            </div>
          </section>

          {/* Evidence Checklist */}
          <section className="lg:col-span-7 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4">
            <div className="border-b border-border-subtle pb-3">
              <h2 className="text-base font-bold text-text-primary">
                Evidence Checklist
              </h2>
              <p className="text-xs text-text-secondary">
                Each item is labelled as Synthetic, Inferred, Verified, or Unavailable.
              </p>
            </div>

            <ul className="space-y-2.5">
              {selectedCase.checklist.map((item) => {
                const isUnavailable = item.provenance === 'Unavailable'
                const isChecked = Boolean(checkedItems[item.id])

                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      disabled={isUnavailable}
                      onClick={() => toggleItem(item)}
                      className={`flex w-full items-start justify-between gap-3 rounded-xl border border-border-subtle p-3.5 text-left transition-colors ${
                        isUnavailable
                          ? 'bg-bg-secondary/30 opacity-75 cursor-not-allowed'
                          : 'bg-bg-secondary/60 hover:bg-bg-secondary'
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <span className="mt-0.5 text-accent-primary shrink-0">
                          {isChecked ? (
                            <CheckSquare className="h-4 w-4" />
                          ) : (
                            <Square className="h-4 w-4 text-text-secondary" />
                          )}
                        </span>
                        <div>
                          <div className="text-sm font-semibold text-text-primary">
                            {item.label}
                          </div>
                          <p className="mt-0.5 text-xs text-text-secondary">
                            {item.detail}
                          </p>
                        </div>
                      </div>

                      <span
                        className="shrink-0 rounded-full border border-border-subtle bg-bg-card px-2.5 py-0.5 text-[11px] font-semibold"
                        style={{ color: PROVENANCE_COLOR[item.provenance] }}
                      >
                        {item.provenance}
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>

            <div className="space-y-3 pt-1">
              {!consent.share && (
                <ConsentBlockedNotice message="Sharing consent (share) is turned off. Enable it in Settings to prepare a demo evidence packet." />
              )}

              <div className="flex flex-wrap items-center justify-between gap-3">
                <button
                  type="button"
                  disabled={!consent.share}
                  onClick={() =>
                    setPacketNotice(
                      `Demo evidence summary prepared locally for ${selectedCase.caseId} (${selectedCase.mandate.merchant}). Live Recovery Ring submission is unavailable in this prototype.`,
                    )
                  }
                  className={`rounded-xl bg-accent-primary px-4 py-2 text-xs font-semibold text-text-on-accent transition-opacity ${
                    consent.share
                      ? 'hover:opacity-90'
                      : 'opacity-50 cursor-not-allowed'
                  }`}
                >
                  Prepare Demo Evidence Packet
                </button>

                {packetNotice && (
                  <p className="text-xs font-medium text-text-secondary">
                    {packetNotice}
                  </p>
                )}
              </div>
            </div>
          </section>
        </div>
      ) : (
        <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-6 text-center text-sm text-text-secondary">
          No Recovery Ring eligible cases found in the demo dataset.
        </div>
      )}
    </div>
  )
}
