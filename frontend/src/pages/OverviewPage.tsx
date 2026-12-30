import {
  AlertTriangle,
  CheckCircle2,
  CreditCard,
  FolderSearch,
  ShieldCheck,
} from 'lucide-react'
import {
  DEMO_MANDATES,
  DEMO_RECENT_ACTIVITY,
  getDashboardMetrics,
} from '../data/demoData'
import { ActivityTimeline } from '../components/overview/ActivityTimeline'
import { MandatePreviewCard } from '../components/overview/MandatePreviewCard'
import { MetricCard } from '../components/overview/MetricCard'
import { ProtectionBanner } from '../components/overview/ProtectionBanner'
import { RiskDonutChart } from '../components/overview/RiskDonutChart'
import { ScenarioAlertCard } from '../components/overview/ScenarioAlertCard'

export function OverviewPage() {
  const metrics = getDashboardMetrics(DEMO_MANDATES)
  const featuredMandate =
    DEMO_MANDATES.find((m) => m.alertLevel === 'high_review') ?? DEMO_MANDATES[0]

  return (
    <div className="w-full space-y-4">
      {/* Welcome Header */}
      <section className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary shadow-sm">
            <ShieldCheck className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-text-primary sm:text-xl">
              Welcome Back, Sanchayan!
            </h1>
            <p className="text-xs text-text-secondary sm:text-sm">
              Your UPI recurring-mandate protection overview
            </p>
          </div>
        </div>

        <div className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-bg-card px-3 py-1 text-xs font-semibold text-text-secondary shadow-xs">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-accent-primary"
          />
          <span>DEMO DATA · {metrics.totalMandates} Synthetic Mandates</span>
        </div>
      </section>

      {/* 4 KPI Cards */}
      <section
        aria-label="Key mandate metrics"
        className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 xl:grid-cols-4"
      >
        <MetricCard
          title="Mandates Monitored"
          value={metrics.totalMandates}
          badgeText="100% dataset"
          tone="blue"
          icon={CreditCard}
          to="/mandates"
        />
        <MetricCard
          title="Suspicious Patterns Detected"
          value={metrics.suspiciousPatterns}
          badgeText={`${metrics.atRiskPercent}% flagged`}
          tone="danger"
          icon={AlertTriangle}
          to="/investigation"
        />
        <MetricCard
          title="Normal Activity"
          value={metrics.normalActivity}
          badgeText={`${metrics.distribution[0].percentage}% safe`}
          tone="success"
          icon={CheckCircle2}
          to="/timeline"
        />
        <MetricCard
          title="Open Investigations"
          value={metrics.openInvestigations}
          badgeText="Needs review"
          tone="warning"
          icon={FolderSearch}
          to="/approvals"
        />
      </section>

      {/* Risk Distribution Donut + Recent Activity */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <RiskDonutChart
          data={metrics.distribution}
          atRiskPercent={metrics.atRiskPercent}
          totalCount={metrics.totalMandates}
        />
        <ActivityTimeline events={DEMO_RECENT_ACTIVITY} />
      </section>

      {/* Mandate Intelligence Preview + Prevent -> Investigate -> Respond Banner */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <MandatePreviewCard mandate={featuredMandate} />
        <ProtectionBanner />
      </section>

      {/* Interactive Scenarios A-E */}
      <ScenarioAlertCard />
    </div>
  )
}
