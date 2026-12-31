import { useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ArrowRight, BarChart3, CheckCircle2, Info } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { ConsentBlockedNotice } from '../components/common/ConsentBlockedNotice'
import { RiskDonutChart } from '../components/overview/RiskDonutChart'
import { useConsent } from '../context/ConsentProvider'
import {
  DEMO_MANDATES,
  getAnalyticsData,
  getApprovalCases,
  getMandateDebitSeries,
} from '../data/demoData'

const AUDIT_STORAGE_KEY = 'mir-approval-audit-v1'

interface StoredAuditEntry {
  caseId: string
  action: 'Approve' | 'Reject' | 'Request Info'
}

function getCaseStatusCounts() {
  const cases = getApprovalCases()
  let entries: StoredAuditEntry[] = []
  try {
    const raw = window.localStorage.getItem(AUDIT_STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed)) entries = parsed
    }
  } catch {
    // Ignore storage read errors
  }

  const latestByCase: Record<string, StoredAuditEntry['action']> = {}
  for (const entry of entries) {
    if (!latestByCase[entry.caseId]) {
      latestByCase[entry.caseId] = entry.action
    }
  }

  let pending = 0
  let approved = 0
  let rejected = 0
  let infoRequested = 0

  for (const c of cases) {
    const action = latestByCase[c.caseId]
    if (action === 'Approve') approved += 1
    else if (action === 'Reject') rejected += 1
    else if (action === 'Request Info') infoRequested += 1
    else pending += 1
  }

  return {
    total: cases.length,
    rows: [
      { label: 'Pending Review', count: pending, colorVar: 'var(--color-status-warning)' },
      { label: 'Approved', count: approved, colorVar: 'var(--color-status-success)' },
      { label: 'Rejected', count: rejected, colorVar: 'var(--color-status-danger)' },
      { label: 'Info requested', count: infoRequested, colorVar: 'var(--color-accent-secondary)' },
    ],
  }
}

export function AnalyticsPage() {
  const navigate = useNavigate()
  const { consent } = useConsent()
  const [selectedMandateId, setSelectedMandateId] = useState<string>('m_501')

  const { metrics, anomalyCategories } = useMemo(() => getAnalyticsData(), [])
  const caseStatus = useMemo(() => getCaseStatusCounts(), [])
  const debitSeries = useMemo(
    () => getMandateDebitSeries(selectedMandateId),
    [selectedMandateId],
  )
  const selectedMandate =
    DEMO_MANDATES.find((m) => m.id === selectedMandateId) ?? DEMO_MANDATES[0]

  return (
    <div className="w-full space-y-4">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
            <BarChart3 className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Analytics
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Mandate risk breakdown, anomaly categories, mandate debit history, and approval workflow status.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA · {metrics.totalMandates} Mandates</span>
        </span>
      </section>

      {/* Row 1: Risk Distribution + Case Status */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <RiskDonutChart
          data={metrics.distribution}
          atRiskPercent={metrics.atRiskPercent}
          totalCount={metrics.totalMandates}
        />

        <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)] flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-bold text-text-primary sm:text-base">
                  Case Status
                </h2>
                <p className="text-xs text-text-secondary">
                  {caseStatus.total} cases requiring human approval
                </p>
              </div>
              <button
                type="button"
                onClick={() => navigate('/approvals')}
                className="inline-flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
              >
                <span>Approval Centre</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <ul className="mt-4 grid grid-cols-2 gap-2.5">
              {caseStatus.rows.map((row) => (
                <li
                  key={row.label}
                  className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3"
                >
                  <div className="flex items-center gap-2 text-xs text-text-secondary">
                    <span
                      aria-hidden="true"
                      className="h-2.5 w-2.5 rounded-full shrink-0"
                      style={{ backgroundColor: row.colorVar }}
                    />
                    <span>{row.label}</span>
                  </div>
                  <div className="mt-1.5 text-xl font-bold text-text-primary tabular-nums">
                    {row.count}
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-4 flex items-start gap-2 rounded-xl border border-border-subtle bg-bg-secondary/40 p-3 text-xs text-text-secondary">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-accent-primary" />
            <div>
              <span className="font-semibold text-text-primary">
                Detection Evaluation:
              </span>{' '}
              Awaiting labelled evaluation results.
            </div>
          </div>
        </div>
      </section>

      {/* Row 2: Selected Mandate Debit History + Anomaly Categories */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)]">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-text-primary sm:text-base">
                Mandate Debit History
              </h2>
              <p className="text-xs text-text-secondary">
                {selectedMandate.merchant} ({selectedMandate.id}) · dated demo debits
              </p>
            </div>

            <select
              aria-label="Select mandate for debit history chart"
              value={selectedMandateId}
              onChange={(e) => setSelectedMandateId(e.target.value)}
              className="h-8 rounded-lg border border-border-subtle bg-bg-secondary px-2.5 text-xs font-medium text-text-primary focus:border-accent-primary focus:outline-none"
            >
              {DEMO_MANDATES.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.merchant} ({m.id})
                </option>
              ))}
            </select>
          </div>

          {!consent.trace ? (
            <div className="mt-4">
              <ConsentBlockedNotice message="Debit history tracing (trace) is turned off." />
            </div>
          ) : (
            <div className="mt-4 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={debitSeries}
                  margin={{ top: 10, right: 16, left: 0, bottom: 0 }}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="var(--color-border-subtle)"
                  />
                  <XAxis
                    dataKey="date"
                    tick={{ fill: 'var(--color-text-secondary)', fontSize: 11 }}
                    axisLine={{ stroke: 'var(--color-border-subtle)' }}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fill: 'var(--color-text-secondary)', fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(val) => `₹${val}`}
                  />
                  <Tooltip
                    formatter={(value) => [`₹${value}`, 'Debit Amount']}
                    contentStyle={{
                      backgroundColor: 'var(--color-bg-elevated)',
                      borderColor: 'var(--color-border-subtle)',
                      borderRadius: '10px',
                      color: 'var(--color-text-primary)',
                      fontSize: '12px',
                    }}
                  />
                  <Line
                    type="linear"
                    dataKey="amountInr"
                    stroke="var(--color-accent-primary)"
                    strokeWidth={2.5}
                    dot={{
                      r: 4.5,
                      fill: 'var(--color-accent-primary)',
                      stroke: 'var(--color-bg-card)',
                      strokeWidth: 2,
                    }}
                    activeDot={{ r: 6 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)]">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-text-primary sm:text-base">
                Anomaly Categories
              </h2>
              <p className="text-xs text-text-secondary">
                Flagged pattern categories across demo mandates
              </p>
            </div>
            <CheckCircle2
              className="h-4 w-4 text-accent-primary"
              aria-hidden="true"
            />
          </div>

          <div className="mt-4 h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={anomalyCategories}
                layout="vertical"
                margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="var(--color-border-subtle)"
                  horizontal={false}
                />
                <XAxis
                  type="number"
                  allowDecimals={false}
                  tick={{ fill: 'var(--color-text-secondary)', fontSize: 11 }}
                  axisLine={{ stroke: 'var(--color-border-subtle)' }}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="category"
                  width={135}
                  tick={{ fill: 'var(--color-text-secondary)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(value) => [`${value} mandates`, 'Count']}
                  contentStyle={{
                    backgroundColor: 'var(--color-bg-elevated)',
                    borderColor: 'var(--color-border-subtle)',
                    borderRadius: '10px',
                    color: 'var(--color-text-primary)',
                    fontSize: '12px',
                  }}
                />
                <Bar
                  dataKey="count"
                  fill="var(--color-accent-secondary)"
                  radius={[0, 6, 6, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>
    </div>
  )
}
