import { useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Info,
  Scale,
  Search,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
} from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ConsentBlockedNotice } from '../components/common/ConsentBlockedNotice'
import { RiskBadge } from '../components/common/RiskBadge'
import { useConsent } from '../context/ConsentProvider'
import {
  DEMO_MANDATES,
  DEMO_SCENARIOS,
  getMandateInvestigation,
} from '../data/demoData'
import { useAnalyzeScenario } from '../hooks/useAnalyzeScenario'
import { mapAlertLevelToLabel } from '../types/mandate'

export function InvestigationPage() {
  const navigate = useNavigate()
  const { consent } = useConsent()
  const [searchParams, setSearchParams] = useSearchParams()
  const [actionNotice, setActionNotice] = useState<string | null>(null)

  const mandateParam = searchParams.get('mandate')
  const scenarioParam = searchParams.get('scenario')

  const {
    mandate,
    scenario,
    analysis: fallbackAnalysis,
    detectionCategory,
    missingData,
  } = getMandateInvestigation(mandateParam, scenarioParam)

  const { analysis, source, isLoading, retry } = useAnalyzeScenario({
    mandateId: mandate.id,
    amountInr: mandate.amountInr,
    consent,
    fallback: fallbackAnalysis,
  })

  const isLinkedCase = mandate.id === 'm_508' || scenario?.id === 'D'
  const isLinkedBlocked = isLinkedCase && !consent.link

  const riskPercent = Math.round(analysis.risk_score * 100)
  const confidencePercent = Math.round(analysis.confidence * 100)

  const handleSelectScenario = (id: string) => {
    setActionNotice(null)
    setSearchParams({ scenario: id })
  }

  const handleSelectMandate = (id: string) => {
    setActionNotice(null)
    setSearchParams({ mandate: id })
  }

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <Search className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Risk Investigation
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Review mandate facts, risk score, reasons, counter-evidence, and missing data. An anomaly is not proof of fraud.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span
            className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold"
            style={{
              color:
                source === 'live'
                  ? 'var(--color-status-success)'
                  : 'var(--color-text-secondary)',
            }}
          >
            <span
              aria-hidden="true"
              className="h-2 w-2 rounded-full"
              style={{
                backgroundColor:
                  source === 'live'
                    ? 'var(--color-status-success)'
                    : 'var(--color-status-warning)',
              }}
            />
            <span>
              {isLoading
                ? 'DEMO DATA: checking backend...'
                : source === 'live'
                  ? 'Live backend'
                  : source === 'auth_required'
                    ? 'DEMO DATA: login required'
                    : 'DEMO DATA: backend offline'}
            </span>
          </span>

          {source === 'auth_required' && !isLoading && (
            <Link
              to="/settings"
              className="rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-accent-primary hover:bg-bg-secondary"
            >
              Sign in
            </Link>
          )}

          {source === 'offline' && !isLoading && (
            <button
              type="button"
              onClick={retry}
              className="rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-accent-primary hover:bg-bg-secondary"
            >
              Retry
            </button>
          )}
        </div>
      </section>

      {/* Scenario & Mandate Switcher */}
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-3.5 shadow-[var(--shadow-panel)]">
        <div className="flex flex-wrap items-center gap-1.5">
          {DEMO_SCENARIOS.map((item) => {
            const active = scenario?.id === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelectScenario(item.id)}
                className={`rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? 'border-accent-primary bg-active-nav-bg text-active-nav-text'
                    : 'border-border-subtle bg-bg-secondary text-text-secondary hover:text-text-primary'
                }`}
              >
                {item.shortLabel}
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-2">
          <label
            htmlFor="mandate-selector"
            className="text-xs font-medium text-text-secondary"
          >
            Mandate:
          </label>
          <select
            id="mandate-selector"
            value={mandate.id}
            onChange={(e) => handleSelectMandate(e.target.value)}
            className="h-9 rounded-xl border border-border-subtle bg-bg-secondary px-3 text-xs font-medium text-text-primary focus:border-accent-primary focus:outline-none"
          >
            {DEMO_MANDATES.map((m) => (
              <option key={m.id} value={m.id}>
                {m.id} — {m.merchant} (₹{m.amountInr})
              </option>
            ))}
          </select>
        </div>
      </section>

      {/* Two-Column Desktop View */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Left Column: Mandate & Transaction Facts */}
        <section
          aria-label="Mandate facts"
          className="lg:col-span-5 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4 self-start"
        >
          <div className="flex items-start justify-between gap-2 border-b border-border-subtle pb-3">
            <div>
              <h2 className="text-base font-bold text-text-primary">
                Mandate Facts
              </h2>
              <p className="text-xs text-text-secondary">
                {scenario ? scenario.title : `${mandate.merchant} (${mandate.id})`}
              </p>
            </div>
            <RiskBadge level={analysis.alert_level} />
          </div>

          <dl className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Merchant</dt>
              <dd className="mt-0.5 font-bold text-text-primary">
                {mandate.merchant}
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Mandate ID</dt>
              <dd className="mt-0.5 font-mono font-semibold text-text-primary">
                {mandate.id}
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Current Amount</dt>
              <dd className="mt-0.5 text-sm font-bold text-text-primary tabular-nums">
                ₹{mandate.amountInr}
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Historical Baseline</dt>
              <dd className="mt-0.5 text-sm font-bold text-text-primary tabular-nums">
                ₹{mandate.baselineInr}
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Frequency</dt>
              <dd className="mt-0.5 font-semibold text-text-primary">
                {mandate.frequency}
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Mandate Age</dt>
              <dd className="mt-0.5 font-semibold text-text-primary tabular-nums">
                {mandate.mandateAgeDays} days
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Previous Debit</dt>
              <dd className="mt-0.5 font-semibold text-text-primary">
                {mandate.previousDebit}
              </dd>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
              <dt className="text-text-secondary">Next Scheduled Debit</dt>
              <dd className="mt-0.5 font-semibold text-text-primary">
                {mandate.nextDebit}
              </dd>
            </div>
          </dl>

          <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3 text-xs">
            <div className="text-text-secondary">Detection Category</div>
            <div className="mt-0.5 font-semibold text-text-primary">
              {detectionCategory}
            </div>
          </div>

          <button
            type="button"
            onClick={() => navigate(`/mandates?mandate=${mandate.id}`)}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-border-subtle bg-bg-secondary px-4 py-2 text-xs font-semibold text-text-primary hover:bg-bg-canvas transition-colors"
          >
            <span>View Mandate History</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </section>

        {/* Right Column: Risk Assessment, Evidence & Missing Data */}
        <section
          aria-label="Risk assessment and evidence"
          className="lg:col-span-7 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border-subtle pb-3">
            <div>
              <h2 className="text-base font-bold text-text-primary">
                Risk Assessment & Evidence
              </h2>
              <p className="text-xs text-text-secondary">
                Classification: {mapAlertLevelToLabel(analysis.alert_level)} · An anomaly is not proof of fraud.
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

          {/* Supporting Reasons & Counter-Evidence */}
          {isLinkedBlocked ? (
            <ConsentBlockedNotice message="Linked-payee correlation (link) is turned off. Linked-payee evidence is hidden." />
          ) : (
            <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
              <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-4">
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

              <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-4">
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

          {/* Missing Data Warnings */}
          <div className="rounded-xl border border-border-subtle bg-bg-secondary/40 p-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-text-primary">
              <AlertTriangle className="h-4 w-4 text-accent-secondary" />
              <span>Missing Data & Prototype Limitations</span>
            </div>
            <ul className="mt-2 space-y-1.5">
              {missingData.map((item) => (
                <li
                  key={item}
                  className="flex items-start gap-2 text-xs leading-relaxed text-text-secondary"
                >
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent-secondary" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Suggested Action & Guardrails */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border-subtle bg-bg-secondary/60 px-4 py-3">
            <div className="min-w-0 flex-1">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
                Suggested Action
              </div>
              <p className="mt-0.5 text-sm font-medium text-text-primary">
                {analysis.suggested_action}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span
                className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-bg-card px-2.5 py-1 text-xs font-semibold"
                style={{
                  color: analysis.requires_human_approval
                    ? 'var(--color-status-warning)'
                    : 'var(--color-status-success)',
                }}
              >
                <UserCheck className="h-3.5 w-3.5" />
                {analysis.requires_human_approval
                  ? 'Human Approval Required'
                  : 'No Approval Needed'}
              </span>

              <span className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-bg-card px-2.5 py-1 text-xs font-semibold text-text-secondary">
                <ShieldCheck className="h-3.5 w-3.5 text-accent-primary" />
                {analysis.recovery_ring_eligible
                  ? 'Recovery Ring Eligible'
                  : 'Recovery Ring Not Needed'}
              </span>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  if (analysis.requires_human_approval) {
                    navigate('/approvals')
                  } else {
                    setActionNotice(
                      'Human approval is not required for this mandate in the prototype.',
                    )
                  }
                }}
                className="rounded-xl bg-accent-primary px-3.5 py-2 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90"
              >
                {analysis.requires_human_approval
                  ? 'Open Approval Centre'
                  : 'Approval Not Needed'}
              </button>

              <button
                type="button"
                disabled={!analysis.recovery_ring_eligible}
                onClick={() => {
                  if (analysis.recovery_ring_eligible) {
                    navigate(`/recovery?mandate=${mandate.id}`)
                  }
                }}
                className={`rounded-xl border border-border-subtle px-3.5 py-2 text-xs font-semibold transition-colors ${
                  analysis.recovery_ring_eligible
                    ? 'bg-bg-secondary text-text-primary hover:bg-bg-canvas'
                    : 'bg-bg-secondary/40 text-text-secondary opacity-60 cursor-not-allowed'
                }`}
              >
                Create Recovery Ring Case
              </button>

              {!analysis.recovery_ring_eligible && (
                <span className="text-xs font-medium text-text-secondary">
                  Not eligible for this scenario
                </span>
              )}
            </div>

            {actionNotice && (
              <p className="text-xs font-medium text-text-secondary">
                {actionNotice}
              </p>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
