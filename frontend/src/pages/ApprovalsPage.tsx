import { useEffect, useMemo, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  HelpCircle,
  History,
  Info,
  Scale,
  ShieldAlert,
  X,
  XCircle,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { ConsentBlockedNotice } from '../components/common/ConsentBlockedNotice'
import { RiskBadge } from '../components/common/RiskBadge'
import { useConsent } from '../context/ConsentProvider'
import { getApprovalCases, type ApprovalCaseItem } from '../data/demoData'

type DecisionAction = 'Approve' | 'Reject' | 'Request Info'

interface AuditEntry {
  id: string
  caseId: string
  mandateId: string
  merchant: string
  action: DecisionAction
  note: string
  timestamp: string
}

const AUDIT_STORAGE_KEY = 'mir-approval-audit-v1'

function loadAuditHistory(): AuditEntry[] {
  try {
    const raw = window.localStorage.getItem(AUDIT_STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function ApprovalsPage() {
  const navigate = useNavigate()
  const { consent } = useConsent()
  const cases = useMemo(() => getApprovalCases(), [])
  const [auditHistory, setAuditHistory] = useState<AuditEntry[]>(loadAuditHistory)
  const [pendingConfirmation, setPendingConfirmation] = useState<{
    item: ApprovalCaseItem
    action: DecisionAction
  } | null>(null)
  const [reviewerNote, setReviewerNote] = useState('')

  useEffect(() => {
    try {
      window.localStorage.setItem(AUDIT_STORAGE_KEY, JSON.stringify(auditHistory))
    } catch {
      // Ignore storage errors
    }
  }, [auditHistory])

  useEffect(() => {
    if (!pendingConfirmation) return
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setPendingConfirmation(null)
      }
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [pendingConfirmation])

  const latestDecisionByCase = useMemo(() => {
    const map: Record<string, AuditEntry> = {}
    for (const entry of auditHistory) {
      if (!map[entry.caseId]) {
        map[entry.caseId] = entry
      }
    }
    return map
  }, [auditHistory])

  const openConfirm = (item: ApprovalCaseItem, action: DecisionAction) => {
    setReviewerNote('')
    setPendingConfirmation({ item, action })
  }

  const handleConfirm = () => {
    if (!pendingConfirmation) return
    const { item, action } = pendingConfirmation
    const newEntry: AuditEntry = {
      id: `aud_${Date.now()}`,
      caseId: item.caseId,
      mandateId: item.mandate.id,
      merchant: item.mandate.merchant,
      action,
      note:
        reviewerNote.trim() ||
        `Local prototype decision: ${action} recorded for ${item.caseId}.`,
      timestamp: new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      }),
    }
    setAuditHistory((prev) => [newEntry, ...prev])
    setPendingConfirmation(null)
    setReviewerNote('')
  }

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <CheckCircle2 className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Approval Centre
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Human-in-the-loop review queue for cases requiring explicit approval. An anomaly is not proof of fraud.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA · {cases.length} Cases</span>
        </span>
      </section>

      {/* Guardrail Disclosure */}
      <section className="flex items-start gap-2.5 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-3.5 text-xs text-text-secondary shadow-[var(--shadow-panel)]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-accent-primary" />
        <p>
          <strong className="text-text-primary">Prototype Notice:</strong> No real bank action happens here. Approving, rejecting, or requesting information only updates the local audit history in your browser and never cancels mandates, blocks debits, or freezes accounts.
        </p>
      </section>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Cases Queue */}
        <section className="space-y-4 xl:col-span-8">
          {cases.map((item) => {
            const confidencePct = Math.round(item.analysis.confidence * 100)
            const uncertaintyPct = 100 - confidencePct
            const latest = latestDecisionByCase[item.caseId]
            const isFinalized =
              latest?.action === 'Approve' || latest?.action === 'Reject'
            const statusLabel =
              latest?.action === 'Approve'
                ? 'Approved'
                : latest?.action === 'Reject'
                  ? 'Rejected'
                  : latest?.action === 'Request Info'
                    ? 'Info requested'
                    : null

            return (
              <article
                key={item.caseId}
                className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border-subtle pb-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-accent-primary">
                        {item.caseId}
                      </span>
                      <h2 className="text-base font-bold text-text-primary">
                        {item.mandate.merchant}
                      </h2>
                      <span className="font-mono text-xs text-text-secondary">
                        {item.mandate.id} · ₹{item.mandate.amountInr}
                      </span>
                    </div>
                    <p className="mt-0.5 text-xs text-text-secondary">
                      Category: {item.detectionCategory}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {statusLabel && (
                      <span className="rounded-full border border-border-subtle bg-bg-secondary px-2.5 py-0.5 text-xs font-semibold text-text-primary">
                        {statusLabel}
                      </span>
                    )}
                    <RiskBadge level={item.analysis.alert_level} />
                  </div>
                </div>

                {/* Proposed Action & Uncertainty */}
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-[1fr_auto]">
                  <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3">
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
                      Proposed Action
                    </div>
                    <p className="mt-0.5 text-sm font-medium text-text-primary">
                      {item.proposedAction}
                    </p>
                  </div>

                  <div className="flex items-center gap-4 rounded-xl border border-border-subtle bg-bg-secondary/60 px-4 py-3">
                    <div>
                      <div className="text-[11px] text-text-secondary">
                        Confidence
                      </div>
                      <div className="text-sm font-bold text-text-primary tabular-nums">
                        {confidencePct}%
                      </div>
                    </div>
                    <div className="h-6 w-px bg-border-subtle" aria-hidden="true" />
                    <div>
                      <div className="text-[11px] text-text-secondary">
                        Uncertainty
                      </div>
                      <div className="text-sm font-bold text-status-warning tabular-nums">
                        {uncertaintyPct}%
                      </div>
                    </div>
                  </div>
                </div>

                {/* Evidence & Counter-Evidence */}
                {item.mandate.id === 'm_508' && !consent.link ? (
                  <ConsentBlockedNotice message="Linked-payee correlation (link) is turned off. Linked-payee evidence is hidden." />
                ) : (
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded-xl border border-border-subtle bg-bg-secondary/40 p-3">
                      <div className="flex items-center gap-1.5 text-xs font-bold text-text-primary">
                        <ShieldAlert className="h-3.5 w-3.5 text-status-warning" />
                        <span>Supporting Evidence</span>
                      </div>
                      <ul className="mt-2 space-y-1.5">
                        {item.analysis.reason_codes.map((reason) => (
                          <li
                            key={reason}
                            className="flex items-start gap-2 text-xs text-text-secondary"
                          >
                            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-status-warning" />
                            <span>{reason}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-xl border border-border-subtle bg-bg-secondary/40 p-3">
                      <div className="flex items-center gap-1.5 text-xs font-bold text-text-primary">
                        <Scale className="h-3.5 w-3.5 text-accent-primary" />
                        <span>Counter-Evidence</span>
                      </div>
                      <ul className="mt-2 space-y-1.5">
                        {item.analysis.counter_evidence.map((counter) => (
                          <li
                            key={counter}
                            className="flex items-start gap-2 text-xs text-text-secondary"
                          >
                            <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-status-success" />
                            <span>{counter}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}

                {/* Actions */}
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={isFinalized}
                      onClick={() => openConfirm(item, 'Approve')}
                      className={`inline-flex items-center gap-1.5 rounded-xl bg-accent-primary px-3 py-1.5 text-xs font-semibold text-text-on-accent transition-opacity ${
                        isFinalized
                          ? 'opacity-50 cursor-not-allowed'
                          : 'hover:opacity-90'
                      }`}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      <span>Approve</span>
                    </button>

                    <button
                      type="button"
                      disabled={isFinalized}
                      onClick={() => openConfirm(item, 'Reject')}
                      className={`inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-1.5 text-xs font-semibold text-status-danger transition-colors ${
                        isFinalized
                          ? 'opacity-50 cursor-not-allowed'
                          : 'hover:bg-bg-canvas'
                      }`}
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      <span>Reject</span>
                    </button>

                    <button
                      type="button"
                      disabled={isFinalized}
                      onClick={() => openConfirm(item, 'Request Info')}
                      className={`inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-secondary px-3 py-1.5 text-xs font-semibold text-text-primary transition-colors ${
                        isFinalized
                          ? 'opacity-50 cursor-not-allowed'
                          : 'hover:bg-bg-canvas'
                      }`}
                    >
                      <HelpCircle className="h-3.5 w-3.5 text-accent-secondary" />
                      <span>Request Info</span>
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={() =>
                      navigate(`/investigation?mandate=${item.mandate.id}`)
                    }
                    className="rounded-xl border border-border-subtle bg-bg-secondary px-3 py-1.5 text-xs font-semibold text-accent-primary hover:bg-bg-canvas transition-colors"
                  >
                    Review Details
                  </button>
                </div>
              </article>
            )
          })}
        </section>

        {/* Local Audit History */}
        <aside className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] self-start xl:col-span-4 space-y-3">
          <div className="flex items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-accent-primary" />
              <h2 className="text-sm font-bold text-text-primary sm:text-base">
                Local Audit History
              </h2>
            </div>
            {auditHistory.length > 0 && (
              <button
                type="button"
                onClick={() => setAuditHistory([])}
                className="text-xs font-semibold text-text-secondary hover:text-text-primary"
              >
                Clear
              </button>
            )}
          </div>

          {auditHistory.length === 0 ? (
            <p className="text-xs text-text-secondary py-4 text-center">
              No decisions recorded yet. Select Approve, Reject, or Request Info on a case to log a local audit entry.
            </p>
          ) : (
            <ul className="space-y-2.5 max-h-[520px] overflow-y-auto pr-1">
              {auditHistory.map((entry) => (
                <li
                  key={entry.id}
                  className="rounded-xl border border-border-subtle bg-bg-secondary/50 p-3 text-xs space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-bold text-text-primary">
                      {entry.caseId} · {entry.action}
                    </span>
                    <span className="text-[11px] text-text-secondary">
                      {entry.timestamp}
                    </span>
                  </div>
                  <div className="text-text-secondary">
                    {entry.merchant} ({entry.mandateId})
                  </div>
                  <p className="text-text-primary leading-snug">{entry.note}</p>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </div>

      {/* Confirmation Dialog */}
      {pendingConfirmation && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="approval-confirm-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-overlay-backdrop p-4"
        >
          <div className="w-full max-w-md rounded-[var(--radius-panel)] border border-border-subtle bg-bg-elevated p-5 shadow-xl space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2
                  id="approval-confirm-title"
                  className="text-base font-bold text-text-primary"
                >
                  Confirm {pendingConfirmation.action}
                </h2>
                <p className="mt-0.5 text-xs text-text-secondary">
                  {pendingConfirmation.item.caseId} ·{' '}
                  {pendingConfirmation.item.mandate.merchant} (
                  {pendingConfirmation.item.mandate.id})
                </p>
              </div>
              <button
                type="button"
                onClick={() => setPendingConfirmation(null)}
                aria-label="Close confirmation dialog"
                className="rounded-lg p-1 text-text-secondary hover:bg-bg-secondary hover:text-text-primary"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <p className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3 text-xs text-text-secondary">
              Confirming records this decision in your local prototype audit history only. No real bank, NPCI, or mandate-blocking action will occur.
            </p>

            <div>
              <label
                htmlFor="reviewer-note"
                className="block text-xs font-semibold text-text-primary"
              >
                Reviewer note (optional)
              </label>
              <textarea
                id="reviewer-note"
                rows={3}
                value={reviewerNote}
                onChange={(e) => setReviewerNote(e.target.value)}
                placeholder="Add rationale or follow-up details..."
                className="mt-1.5 w-full rounded-xl border border-border-subtle bg-bg-secondary p-2.5 text-xs text-text-primary placeholder:text-text-secondary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div className="flex items-center justify-end gap-2">
              <button
                type="button"
                onClick={() => setPendingConfirmation(null)}
                className="rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2 text-xs font-semibold text-text-primary hover:bg-bg-canvas"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirm}
                className="rounded-xl bg-accent-primary px-3.5 py-2 text-xs font-semibold text-text-on-accent hover:opacity-90"
              >
                Confirm {pendingConfirmation.action}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
