import { useEffect, useState, type FormEvent } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Scale,
  Send,
  ShieldAlert,
  UserCheck,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { RiskBadge } from '../components/common/RiskBadge'
import { useAuth } from '../context/AuthProvider'
import { useConsent } from '../context/ConsentProvider'
import {
  analyzeMandate,
  ApiStatusError,
  fetchAnalyzePresets,
  isValidDecision,
  type AnalyzeRequest,
} from '../services/api'
import type {
  AnalyzeDecision,
  AnalyzeResponse,
  BillCategory,
} from '../types/mandate'

type PresetId =
  | 'PS2_trial_jump'
  | 'PS2_3am_salary_retry'
  | 'PS2_critical_electricity'

interface IncomingFormState {
  mandate_id: string
  merchant_id: string
  merchant_name: string
  amount_inr: string
  trial_amount_inr: string
  agreed_amount_inr: string
  bill_category: BillCategory
  retry_attempt: string
  timestamp: string
  last_salary_credit_at: string
  scenario_tag: string
}

const BILL_CATEGORIES: BillCategory[] = [
  'ott',
  'saas',
  'gym',
  'electricity',
  'broadband',
  'sip',
  'emi',
  'other',
]

const CRITICAL_CATEGORIES = new Set<BillCategory>([
  'electricity',
  'broadband',
  'sip',
  'emi',
])

const DEFAULT_PRESETS: Record<
  PresetId,
  { label: string; form: IncomingFormState }
> = {
  PS2_trial_jump: {
    label: '₹99 trial to ₹1,999',
    form: {
      mandate_id: 'm_502',
      merchant_id: 'merch_quickfit',
      merchant_name: 'QuickFit Pro Trial',
      amount_inr: '1999',
      trial_amount_inr: '99',
      agreed_amount_inr: '99',
      bill_category: 'saas',
      retry_attempt: '1',
      timestamp: '2027-01-02T10:15:00+05:30',
      last_salary_credit_at: '',
      scenario_tag: 'PS2_trial_jump',
    },
  },
  PS2_3am_salary_retry: {
    label: '3 AM IST retry after salary',
    form: {
      mandate_id: 'm_503',
      merchant_id: 'merch_fitpulse',
      merchant_name: 'FitPulse Club',
      amount_inr: '799',
      trial_amount_inr: '',
      agreed_amount_inr: '199',
      bill_category: 'ott',
      retry_attempt: '4',
      timestamp: '2027-01-02T03:15:00+05:30',
      last_salary_credit_at: '2027-01-02T00:10:00+05:30',
      scenario_tag: 'PS2_3am_salary_retry',
    },
  },
  PS2_critical_electricity: {
    label: 'Higher electricity bill',
    form: {
      mandate_id: 'm_516',
      merchant_id: 'merch_gridpower',
      merchant_name: 'CityGrid Electricity',
      amount_inr: '3100',
      trial_amount_inr: '',
      agreed_amount_inr: '1400',
      bill_category: 'electricity',
      retry_attempt: '1',
      timestamp: '2027-01-02T11:00:00+05:30',
      last_salary_credit_at: '',
      scenario_tag: 'PS2_critical_electricity',
    },
  },
}

function toNullableNumber(val: string): number | null {
  const trimmed = val.trim()
  if (!trimmed) return null
  const num = Number(trimmed)
  return Number.isFinite(num) ? num : null
}

function evaluateLocalIncomingDebit(form: IncomingFormState): AnalyzeResponse {
  const amount = Math.max(0, Number(form.amount_inr) || 0)
  const trial = toNullableNumber(form.trial_amount_inr)
  const agreed = toNullableNumber(form.agreed_amount_inr)
  const retry = Math.max(1, Math.floor(Number(form.retry_attempt) || 1))
  const isCritical = CRITICAL_CATEGORIES.has(form.bill_category)
  const is3AmWindow = /T0[0-5]:/.test(form.timestamp)
  const hasSalaryCredit = form.last_salary_credit_at.trim().length > 0

  if (isCritical) {
    const baseline = agreed ?? amount
    const jumpPct =
      baseline > 0 ? Math.round(((amount - baseline) / baseline) * 100) : 0

    if (amount > baseline * 1.25) {
      return {
        alert_level: 'review',
        decision: 'hold_for_approval',
        risk_score: 0.48,
        confidence: 0.81,
        reason_codes: [
          `Variable ${form.bill_category} bill higher than agreed baseline: ₹${amount} vs ₹${baseline} (+${jumpPct}%)`,
        ],
        counter_evidence: [
          `Critical bill protection applied (${form.bill_category}): never auto-declined on amount alone to avoid service cutoff`,
        ],
        suggested_action:
          'Hold for quick user confirmation; never recommend decline solely on critical-bill amount variance',
        requires_human_approval: true,
        recovery_ring_eligible: false,
      }
    }

    return {
      alert_level: 'normal',
      decision: 'allow',
      risk_score: 0.12,
      confidence: 0.92,
      reason_codes: [
        `Critical ${form.bill_category} bill (₹${amount}) within expected range`,
      ],
      counter_evidence: ['Critical utility mandate with consistent billing'],
      suggested_action: 'Allow routine critical-bill debit',
      requires_human_approval: false,
      recovery_ring_eligible: false,
    }
  }

  if (trial !== null && trial > 0 && amount > trial * 2) {
    const jumpPct = Math.round(((amount - trial) / trial) * 100)
    return {
      alert_level: 'high_review',
      decision: 'recommend_decline',
      risk_score: 0.91,
      confidence: 0.93,
      reason_codes: [
        `Silent post-trial price jump: ₹${amount} vs ₹${trial} trial price (+${jumpPct}%)`,
      ],
      counter_evidence: [
        'No shared downstream fraud-ring identifiers detected in local check',
      ],
      suggested_action:
        'Recommend declining pre-debit authorization pending explicit user approval',
      requires_human_approval: true,
      recovery_ring_eligible: false,
    }
  }

  if (retry >= 3 && (is3AmWindow || hasSalaryCredit)) {
    return {
      alert_level: 'high_review',
      decision: 'hold_for_approval',
      risk_score: 0.84,
      confidence: 0.87,
      reason_codes: [
        `Off-peak retry loop: attempt #${retry} at ${form.timestamp} shortly after salary credit`,
        agreed !== null && amount > agreed
          ? `Amount ₹${amount} exceeds agreed ₹${agreed} baseline`
          : 'Repeated off-hours debit retries detected',
      ],
      counter_evidence: [
        'Requires user confirmation before any escalation; no automatic bank block',
      ],
      suggested_action:
        'Hold authorization for explicit human approval before proceeding',
      requires_human_approval: true,
      recovery_ring_eligible: false,
    }
  }

  return {
    alert_level: 'normal',
    decision: 'allow',
    risk_score: 0.14,
    confidence: 0.9,
    reason_codes: [
      `Incoming ₹${amount} debit aligns with expected ${form.bill_category} mandate parameters`,
    ],
    counter_evidence: ['No trial jump or off-peak retry loop detected'],
    suggested_action: 'Allow simulated pre-debit request',
    requires_human_approval: false,
    recovery_ring_eligible: false,
  }
}

const DECISION_META: Record<
  AnalyzeDecision,
  { label: string; colorVar: string }
> = {
  allow: { label: 'Allow', colorVar: 'var(--color-status-success)' },
  hold_for_approval: {
    label: 'Hold for Approval',
    colorVar: 'var(--color-status-warning)',
  },
  recommend_decline: {
    label: 'Recommend Decline',
    colorVar: 'var(--color-status-danger)',
  },
}

const PRESET_IDS: PresetId[] = [
  'PS2_trial_jump',
  'PS2_3am_salary_retry',
  'PS2_critical_electricity',
]

const AUDIT_STORAGE_KEY = 'mir-approval-audit-v1'

export function IncomingDebitPage() {
  const { accessToken, clearSession } = useAuth()
  const { consent } = useConsent()

  const [presets, setPresets] = useState(DEFAULT_PRESETS)
  const [selectedPreset, setSelectedPreset] =
    useState<PresetId>('PS2_trial_jump')
  const [form, setForm] = useState<IncomingFormState>(
    DEFAULT_PRESETS.PS2_trial_jump.form,
  )

  const [result, setResult] = useState<AnalyzeResponse>(() =>
    evaluateLocalIncomingDebit(DEFAULT_PRESETS.PS2_trial_jump.form),
  )
  const [sourceLabel, setSourceLabel] = useState<string>(
    accessToken ? 'DEMO DATA: ready to simulate' : 'DEMO DATA: login required',
  )
  const [isLive, setIsLive] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [localApprovalNote, setLocalApprovalNote] = useState<string | null>(
    null,
  )

  useEffect(() => {
    if (!accessToken) return
    let cancelled = false

    fetchAnalyzePresets(accessToken)
      .then((remote) => {
        if (cancelled) return
        setPresets((prev) => {
          const next = { ...prev }
          for (const id of PRESET_IDS) {
            const p = remote[id]
            if (!p) continue
            next[id] = {
              ...prev[id],
              form: {
                ...prev[id].form,
                mandate_id: p.mandate_id ?? prev[id].form.mandate_id,
                merchant_id: p.merchant_id ?? prev[id].form.merchant_id,
                merchant_name: p.merchant_name ?? prev[id].form.merchant_name,
                amount_inr:
                  typeof p.amount_inr === 'number'
                    ? String(p.amount_inr)
                    : prev[id].form.amount_inr,
                trial_amount_inr:
                  p.trial_amount_inr !== undefined
                    ? p.trial_amount_inr === null
                      ? ''
                      : String(p.trial_amount_inr)
                    : prev[id].form.trial_amount_inr,
                agreed_amount_inr:
                  p.agreed_amount_inr !== undefined
                    ? p.agreed_amount_inr === null
                      ? ''
                      : String(p.agreed_amount_inr)
                    : prev[id].form.agreed_amount_inr,
                bill_category: p.bill_category ?? prev[id].form.bill_category,
                retry_attempt:
                  typeof p.retry_attempt === 'number'
                    ? String(p.retry_attempt)
                    : prev[id].form.retry_attempt,
                timestamp: p.timestamp ?? prev[id].form.timestamp,
                last_salary_credit_at:
                  p.last_salary_credit_at !== undefined
                    ? (p.last_salary_credit_at ?? '')
                    : prev[id].form.last_salary_credit_at,
              },
            }
          }
          return next
        })
      })
      .catch(() => {
        // Optional endpoint; keep local presets if missing or offline
      })

    return () => {
      cancelled = true
    }
  }, [accessToken])

  const handleSelectPreset = (id: PresetId) => {
    setSelectedPreset(id)
    const nextForm = presets[id].form
    setForm(nextForm)
    setLocalApprovalNote(null)
    setIsLive(false)
    setSourceLabel(
      accessToken ? 'DEMO DATA: ready to simulate' : 'DEMO DATA: login required',
    )
    setResult(evaluateLocalIncomingDebit(nextForm))
  }

  const handleAnalyzeSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setLocalApprovalNote(null)

    const localFallback = evaluateLocalIncomingDebit(form)

    if (!accessToken) {
      setIsLive(false)
      setSourceLabel('DEMO DATA: login required')
      setResult(localFallback)
      return
    }

    const payload: AnalyzeRequest = {
      user_id: 'u_101',
      mandate_id: form.mandate_id.trim() || 'm_sim',
      merchant_id: form.merchant_id.trim() || 'merch_sim',
      merchant_name: form.merchant_name.trim() || undefined,
      amount_inr: Math.max(0, Number(form.amount_inr) || 0),
      timestamp: form.timestamp.trim() || new Date().toISOString(),
      consent: {
        trace: consent.trace,
        share: consent.share,
        link: consent.link,
      },
      trial_amount_inr: toNullableNumber(form.trial_amount_inr),
      agreed_amount_inr: toNullableNumber(form.agreed_amount_inr),
      bill_category: form.bill_category,
      retry_attempt: Math.max(1, Math.floor(Number(form.retry_attempt) || 1)),
      last_salary_credit_at: form.last_salary_credit_at.trim() || null,
      scenario_tag: form.scenario_tag || undefined,
    }

    setIsSubmitting(true)
    try {
      const liveResponse = await analyzeMandate(payload, accessToken)
      if (!isValidDecision(liveResponse.decision)) {
        setIsLive(false)
        setSourceLabel('DEMO DATA: no decision returned')
        setResult(localFallback)
      } else {
        setIsLive(true)
        setSourceLabel('Live backend')
        setResult(liveResponse)
      }
    } catch (err: unknown) {
      setIsLive(false)
      if (err instanceof ApiStatusError && err.status === 401) {
        clearSession()
        setSourceLabel('DEMO DATA: login required')
      } else {
        setSourceLabel('DEMO DATA: backend offline')
      }
      setResult(localFallback)
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleLocalApprove = () => {
    const entry = {
      id: `aud_${Date.now()}`,
      caseId: `SIM-${form.mandate_id.replace('m_', '')}`,
      mandateId: form.mandate_id,
      merchant: form.merchant_name || form.merchant_id,
      action: 'Approve' as const,
      note: `Local simulation approval recorded (no real bank block or NPCI action).`,
      timestamp: new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      }),
    }
    try {
      const raw = window.localStorage.getItem(AUDIT_STORAGE_KEY)
      const existing = raw ? JSON.parse(raw) : []
      const next = Array.isArray(existing) ? [entry, ...existing] : [entry]
      window.localStorage.setItem(AUDIT_STORAGE_KEY, JSON.stringify(next))
    } catch {
      // Ignore storage errors
    }
    setLocalApprovalNote(
      `Local approval recorded for ${form.mandate_id}. Prototype only — no real bank debit block or NPCI action occurs.`,
    )
  }

  const decisionKey: AnalyzeDecision = result.decision ?? 'hold_for_approval'
  const decisionMeta = DECISION_META[decisionKey]

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <Send className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
                Incoming Debit Request
              </h1>
              <span className="rounded-md border border-border-subtle bg-accent-soft px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide text-accent-primary">
                Simulation
              </span>
            </div>
            <p className="text-xs text-text-secondary sm:text-sm">
              Pre-debit authorization check simulation. No real bank block, NPCI call, or payment freeze occurs.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span
            className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold"
            style={{
              color: isLive
                ? 'var(--color-status-success)'
                : 'var(--color-text-secondary)',
            }}
          >
            <span
              aria-hidden="true"
              className="h-2 w-2 rounded-full"
              style={{
                backgroundColor: isLive
                  ? 'var(--color-status-success)'
                  : 'var(--color-status-warning)',
              }}
            />
            <span>{sourceLabel}</span>
          </span>
          {!accessToken && (
            <Link
              to="/settings"
              className="rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-accent-primary hover:bg-bg-secondary"
            >
              Sign in
            </Link>
          )}
        </div>
      </section>

      {/* Preset Selector */}
      <section className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-3.5 shadow-[var(--shadow-panel)]">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-text-secondary mr-1">
            Presets:
          </span>
          {(Object.keys(presets) as PresetId[]).map((id) => {
            const active = selectedPreset === id
            return (
              <button
                key={id}
                type="button"
                onClick={() => handleSelectPreset(id)}
                className={`rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? 'border-accent-primary bg-active-nav-bg text-active-nav-text'
                    : 'border-border-subtle bg-bg-secondary text-text-secondary hover:text-text-primary'
                }`}
              >
                {presets[id].label}
              </button>
            )
          })}
        </div>
      </section>

      {/* Two-Column Layout: Form Left, Decision & Reasons Right */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <form
          onSubmit={handleAnalyzeSubmit}
          className="lg:col-span-6 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-3"
        >
          <h2 className="text-base font-bold text-text-primary border-b border-border-subtle pb-2.5">
            Simulated Debit Payload
          </h2>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
            <div>
              <label className="block font-semibold text-text-secondary">
                Mandate ID
              </label>
              <input
                type="text"
                value={form.mandate_id}
                onChange={(e) =>
                  setForm((f) => ({ ...f, mandate_id: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 font-mono text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Merchant ID
              </label>
              <input
                type="text"
                value={form.merchant_id}
                onChange={(e) =>
                  setForm((f) => ({ ...f, merchant_id: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 font-mono text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Amount (₹ INR)
              </label>
              <input
                type="number"
                min="0"
                step="any"
                value={form.amount_inr}
                onChange={(e) =>
                  setForm((f) => ({ ...f, amount_inr: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Bill Category
              </label>
              <select
                value={form.bill_category}
                onChange={(e) =>
                  setForm((f) => ({
                    ...f,
                    bill_category: e.target.value as BillCategory,
                  }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-text-primary focus:border-accent-primary focus:outline-none"
              >
                {BILL_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Trial Amount (₹, optional)
              </label>
              <input
                type="number"
                min="0"
                step="any"
                placeholder="null"
                value={form.trial_amount_inr}
                onChange={(e) =>
                  setForm((f) => ({ ...f, trial_amount_inr: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Agreed Amount (₹, optional)
              </label>
              <input
                type="number"
                min="0"
                step="any"
                placeholder="null"
                value={form.agreed_amount_inr}
                onChange={(e) =>
                  setForm((f) => ({ ...f, agreed_amount_inr: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Retry Attempt
              </label>
              <input
                type="number"
                min="1"
                value={form.retry_attempt}
                onChange={(e) =>
                  setForm((f) => ({ ...f, retry_attempt: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-semibold text-text-secondary">
                Timestamp
              </label>
              <input
                type="text"
                value={form.timestamp}
                onChange={(e) =>
                  setForm((f) => ({ ...f, timestamp: e.target.value }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 font-mono text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block font-semibold text-text-secondary">
                Last Salary Credit At (optional ISO-8601)
              </label>
              <input
                type="text"
                placeholder="null"
                value={form.last_salary_credit_at}
                onChange={(e) =>
                  setForm((f) => ({
                    ...f,
                    last_salary_credit_at: e.target.value,
                  }))
                }
                className="mt-1 h-9 w-full rounded-xl border border-border-subtle bg-bg-secondary px-3 font-mono text-text-primary focus:border-accent-primary focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
            <button
              type="submit"
              disabled={isSubmitting}
              className="rounded-xl bg-accent-primary px-4 py-2 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90 disabled:opacity-60"
            >
              {isSubmitting ? 'Analyzing...' : 'Simulate Pre-Debit Check'}
            </button>
            <span className="text-[11px] text-text-secondary">
              Consent: trace={String(consent.trace)}, share=
              {String(consent.share)}, link={String(consent.link)} (
              <Link to="/settings" className="text-accent-primary hover:underline">
                Settings
              </Link>
              )
            </span>
          </div>
        </form>

        {/* Decision & Reasons */}
        <section className="lg:col-span-6 rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] space-y-4 self-start">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border-subtle pb-3">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wide text-text-secondary">
                Simulated Decision
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-2">
                <span
                  className="inline-flex items-center rounded-full border px-3 py-1 text-xs font-bold"
                  style={{
                    color: decisionMeta.colorVar,
                    borderColor: `color-mix(in srgb, ${decisionMeta.colorVar} 35%, transparent)`,
                    backgroundColor: `color-mix(in srgb, ${decisionMeta.colorVar} 14%, transparent)`,
                  }}
                >
                  {decisionMeta.label}
                </span>
                <RiskBadge level={result.alert_level} />
              </div>
            </div>

            <div className="flex items-center gap-4">
              <div className="text-right">
                <div className="text-[11px] text-text-secondary">Risk Score</div>
                <div className="text-base font-bold text-text-primary tabular-nums">
                  {result.risk_score.toFixed(2)}
                </div>
              </div>
              <div className="h-7 w-px bg-border-subtle" aria-hidden="true" />
              <div className="text-right">
                <div className="text-[11px] text-text-secondary">Confidence</div>
                <div className="text-base font-bold text-text-primary tabular-nums">
                  {Math.round(result.confidence * 100)}%
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3.5">
              <div className="flex items-center gap-2 text-xs font-bold text-text-primary">
                <ShieldAlert className="h-4 w-4 text-status-warning" />
                <span>Reasons</span>
              </div>
              <ul className="mt-2 space-y-1.5">
                {result.reason_codes.map((reason) => (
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

            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3.5">
              <div className="flex items-center gap-2 text-xs font-bold text-text-primary">
                <Scale className="h-4 w-4 text-accent-primary" />
                <span>Counter-Evidence</span>
              </div>
              <ul className="mt-2 space-y-1.5">
                {result.counter_evidence.map((counter) => (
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

            <div className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3.5 text-xs">
              <div className="font-semibold text-text-secondary">
                Suggested Action
              </div>
              <p className="mt-0.5 font-medium text-text-primary">
                {result.suggested_action}
              </p>
            </div>
          </div>

          <div className="space-y-2 border-t border-border-subtle pt-3">
            <button
              type="button"
              onClick={handleLocalApprove}
              className="inline-flex items-center gap-2 rounded-xl bg-accent-primary px-4 py-2 text-xs font-semibold text-text-on-accent transition-opacity hover:opacity-90"
            >
              <UserCheck className="h-4 w-4" />
              <span>Approve Locally (Prototype Only)</span>
            </button>

            {localApprovalNote && (
              <p className="text-xs font-medium text-status-success">
                {localApprovalNote}
              </p>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
