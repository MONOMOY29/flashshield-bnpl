import { CheckCircle2, Shield } from 'lucide-react'

const JOURNEY_STEPS = [
  'Prevent: Establish recurring mandate baselines before anomalies escalate',
  'Investigate: Surface reason codes, counter-evidence, and confidence scores',
  'Respond: Prepare human-approved Recovery Ring evidence packets',
]

export function ProtectionBanner() {
  return (
    <div className="relative flex flex-col justify-between overflow-hidden rounded-[var(--radius-panel)] border border-border-subtle bg-bg-elevated p-4 sm:p-5 shadow-[var(--shadow-panel)]">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full opacity-20 blur-2xl"
        style={{ backgroundColor: 'var(--color-accent-primary)' }}
      />

      <div className="relative flex items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center rounded-full border border-border-subtle bg-accent-soft px-2.5 py-0.5 text-[11px] font-bold tracking-wide text-accent-primary uppercase">
            Prevent → Investigate → Respond
          </span>
          <h2 className="mt-2.5 text-lg font-bold leading-snug text-text-primary">
            Smarter Protection for Your UPI Mandates
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-text-secondary">
            Review unusual debit patterns with explainable evidence and explicit human approval. No automatic bank freezes or guaranteed recovery are claimed.
          </p>
        </div>

        <div className="relative hidden sm:flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-border-subtle bg-accent-soft text-accent-primary">
          <Shield className="h-7 w-7" strokeWidth={1.8} />
          <span
            aria-hidden="true"
            className="absolute text-xs font-bold leading-none"
          >
            ₹
          </span>
        </div>
      </div>

      <ul className="relative mt-4 space-y-2">
        {JOURNEY_STEPS.map((step) => (
          <li
            key={step}
            className="flex items-start gap-2 text-xs text-text-primary"
          >
            <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent-primary" />
            <span>{step}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
