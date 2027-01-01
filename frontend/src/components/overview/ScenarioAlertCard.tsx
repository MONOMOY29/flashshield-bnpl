import { useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Scale,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthProvider'
import { useConsent } from '../../context/ConsentProvider'
import { DEMO_SCENARIOS } from '../../data/demoData'
import { useAnalyzeScenario } from '../../hooks/useAnalyzeScenario'
import { mapAlertLevelToLabel } from '../../types/mandate'
import { ConsentBlockedNotice } from '../common/ConsentBlockedNotice'
import { RiskBadge } from '../common/RiskBadge'

export function ScenarioAlertCard() {
  const navigate = useNavigate()
  const { isAuthenticated } = useAuth()
  const { consent } = useConsent()
  const [selectedId, setSelectedId] = useState<'A' | 'B' | 'C' | 'D' | 'E'>('B')
  const [notice, setNotice] = useState<string | null>(null)

  const scenario =
    DEMO_SCENARIOS.find((item) => item.id === selectedId) ?? DEMO_SCENARIOS[1]
  const { analysis, backendResult, source, isLoading, error, retry } =
    useAnalyzeScenario({
      scenarioId: scenario.id,
      mandateId: scenario.mandateId,
      consent,
      fallback: scenario.analysis,
    })
  const isLinkedBlocked = scenario.id === 'D' && !consent.link

  const riskPercent = Math.round(analysis.risk_score * 100)
  const confidencePercent = Math.round(analysis.confidence * 100)

  const handleSelectScenario = (id: 'A' | 'B' | 'C' | 'D' | 'E') => {
    setSelectedId(id)
    setNotice(null)
  }

  return (
    <section
      aria-label="Scenario simulator"
      className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-5 sm:p-6 shadow-[var(--shadow-panel)]"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-bold text-text-primary">
              Demo Scenarios (A–E)
            </h2>
            <span
              className="inline-flex items-center gap-1.5 rounded-md border border-border-subtle bg-bg-secondary px-2 py-0.5 text-[11px] font-semibold"
              style={{
                color:
                  source === 'live'
                    ? 'var(--color-status-success)'
                    : 'var(--color-text-secondary)',
              }}
            >
              <span
                aria-hidden="true"
                className="h-1.5 w-1.5 rounded-full"
                style={{
                  backgroundColor:
                    source === 'live'
                      ? 'var(--color-status-success)'
                      : 'var(--color-status-warning)',
                }}
              />
              {isLoading
                ? 'Checking backend...'
                : source === 'live' && backendResult
                  ? `Live (${backendResult.detection.engine})`
                  : isAuthenticated
                    ? 'DEMO DATA: backend offline'
                    : 'DEMO DATA: sign in for live API'}
            </span>
            {source === 'fallback' && isAuthenticated && !isLoading && (
              <button
                type="button"
                onClick={retry}
                className="rounded-md border border-border-subtle bg-bg-secondary px-2 py-0.5 text-[11px] font-semibold text-accent-primary hover:bg-bg-canvas"
              >
                Retry
              </button>
            )}
          </div>
          <p className="mt-1 text-xs text-text-secondary">
            Select a demo scenario to see the evidence. An anomaly is not proof of fraud.
          </p>
          {error && (
            <p className="mt-1 text-[11px] font-medium text-status-warning">
              Live API notice: {error}
            </p>
          )}
        </div>

        <RiskBadge level={analysis.alert_level} />
      </div>

      {/* Scenario Selector Pills */}
      <div
        role="tablist"
        aria-label="Select demo scenario"
        className="mt-4 flex flex-wrap gap-2"
      >
        {DEMO_SCENARIOS.map((item) => {
          const active = item.id === scenario.id
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => handleSelectScenario(item.id)}
              className={`rounded-xl border px-3 py-2 text-xs font-semibold transition-all ${
                active
                  ? 'border-accent-primary bg-active-nav-bg text-active-nav-text shadow-[var(--shadow-glow)]'
                  : 'border-border-subtle bg-bg-secondary text-text-secondary hover:text-text-primary'
              }`}
            >
              {item.shortLabel}
            </button>
          )
        })}
      </div>

      {/* Explainable Alert Card */}
      <div className="mt-5 rounded-2xl border border-border-subtle bg-bg-secondary/60 p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border-subtle pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-bold text-text-primary">
                {scenario.title}
              </h3>
              <span className="font-mono text-xs text-text-secondary">
                {scenario.mandateId} · {scenario.merchant} · ₹{scenario.amountInr}
              </span>
            </div>
            <p className="mt-1 text-xs text-text-secondary">
              {scenario.subtitle}
            </p>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right">
              <div className="text-[11px] font-medium text-text-secondary">
                Risk Score
              </div>
              <div className="text-lg font-bold text-text-primary tabular-nums">
                {analysis.risk_score.toFixed(2)}{' '}
                <span className="text-xs font-medium text-text-secondary">
                  ({riskPercent}%)
                </span>
              </div>
            </div>
            <div className="h-8 w-px bg-border-subtle" aria-hidden="true" />
            <div className="text-right">
              <div className="text-[11px] font-medium text-text-secondary">
                Confidence
              </div>
              <div className="text-lg font-bold text-text-primary tabular-nums">
                {confidencePercent}%
              </div>
            </div>
          </div>
        </div>

        {/* Reasons & Counter-Evidence */}
        {isLinkedBlocked ? (
          <div className="mt-4">
            <ConsentBlockedNotice message="Linked-payee correlation (link) is turned off. Linked-payee evidence is hidden." />
          </div>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-border-subtle bg-bg-card p-4">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-text-primary">
                <ShieldAlert className="h-4 w-4 text-status-warning" />
                <span>Reason Codes</span>
              </div>
              <ul className="mt-2.5 space-y-2">
                {analysis.reason_codes.map((reason) => (
                  <li
                    key={reason}
                    className="flex items-start gap-2 text-xs leading-relaxed text-text-secondary"
                  >
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-status-warning" />
                    <span>{reason}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-border-subtle bg-bg-card p-4">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-text-primary">
                <Scale className="h-4 w-4 text-accent-primary" />
                <span>Counter-Evidence</span>
              </div>
              <ul className="mt-2.5 space-y-2">
                {analysis.counter_evidence.map((counter) => (
                  <li
                    key={counter}
                    className="flex items-start gap-2 text-xs leading-relaxed text-text-secondary"
                  >
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-status-success" />
                    <span>{counter}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {/* Suggested Action & Guardrail Status */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border-subtle bg-bg-card px-4 py-3">
          <div className="min-w-0 flex-1">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
              Suggested Action ({mapAlertLevelToLabel(analysis.alert_level)})
            </div>
            <p className="mt-0.5 text-sm font-medium text-text-primary">
              {analysis.suggested_action}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {backendResult?.detection.restraint_applied && (
              <span className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-bg-secondary px-2.5 py-1 text-xs font-semibold text-accent-primary">
                Restraint Applied
              </span>
            )}

            <span
              className="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold"
              style={{
                color: analysis.requires_human_approval
                  ? 'var(--color-status-warning)'
                  : 'var(--color-status-success)',
                borderColor: 'var(--color-border-subtle)',
                backgroundColor: 'var(--color-bg-secondary)',
              }}
            >
              <UserCheck className="h-3.5 w-3.5" />
              {analysis.requires_human_approval
                ? 'Human Approval Required'
                : 'No Approval Needed'}
            </span>

            <span className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-bg-secondary px-2.5 py-1 text-xs font-semibold text-text-secondary">
              <ShieldCheck className="h-3.5 w-3.5 text-accent-primary" />
              {analysis.recovery_ring_eligible
                ? 'Escalation Recommended'
                : 'Escalation Not Recommended'}
            </span>
          </div>
        </div>

        {backendResult &&
          (backendResult.detection.entity_graph_signals.length > 0 ||
            backendResult.detection.linked_case_candidates.length > 0) &&
          !isLinkedBlocked && (
            <div className="mt-4 rounded-xl border border-border-subtle bg-bg-card p-3.5 space-y-2">
              <div className="text-[11px] font-bold uppercase tracking-wide text-text-primary">
                Entity Relationship Signals & Unconfirmed Candidates (relationship ≠ confirmed fraud)
              </div>
              {backendResult.detection.entity_graph_signals.length > 0 && (
                <ul className="space-y-1 text-xs text-text-secondary">
                  {backendResult.detection.entity_graph_signals.map((sig) => (
                    <li key={sig} className="font-mono text-[11px]">
                      • {sig}
                    </li>
                  ))}
                </ul>
              )}
              {backendResult.detection.linked_case_candidates.length > 0 && (
                <ul className="space-y-1 text-xs text-text-secondary">
                  {backendResult.detection.linked_case_candidates.map((cand) => (
                    <li key={cand} className="font-mono text-[11px]">
                      → {cand}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

        {/* Actions (no dead buttons) */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => navigate(`/investigation?scenario=${scenario.id}`)}
              className="rounded-xl bg-accent-primary px-3.5 py-2 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90"
            >
              Open Risk Investigation
            </button>

            <button
              type="button"
              onClick={() => {
                if (analysis.requires_human_approval) {
                  navigate('/approvals')
                } else {
                  setNotice(
                    'This scenario does not require human approval or Recovery Ring escalation in the prototype.',
                  )
                }
              }}
              className="rounded-xl border border-border-subtle bg-bg-card px-3.5 py-2 text-xs font-semibold text-text-primary hover:bg-bg-secondary transition-colors"
            >
              {analysis.requires_human_approval
                ? 'Review in Approval Centre'
                : 'Escalation Not Applicable'}
            </button>
          </div>

          {notice && (
            <p className="text-xs font-medium text-text-secondary">{notice}</p>
          )}
        </div>
      </div>
    </section>
  )
}
