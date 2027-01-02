export type AlertLevel = 'normal' | 'review' | 'high_review'

export type AnalyzeDecision = 'allow' | 'hold_for_approval' | 'recommend_decline'

export type BillCategory =
  | 'ott'
  | 'saas'
  | 'gym'
  | 'electricity'
  | 'broadband'
  | 'sip'
  | 'emi'
  | 'other'

export type RiskCategoryLabel = 'Safe' | 'Suspicious' | 'High Risk'

export interface AnalyzeResponse {
  alert_level: AlertLevel
  decision?: AnalyzeDecision
  risk_score: number
  confidence: number
  reason_codes: string[]
  counter_evidence: string[]
  suggested_action: string
  requires_human_approval: boolean
  recovery_ring_eligible: boolean
}

export interface DemoMandate {
  id: string
  merchant: string
  merchantId: string
  amountInr: number
  baselineInr: number
  frequency: 'Monthly' | 'Weekly' | 'Quarterly'
  nextDebit: string
  previousDebit: string
  mandateAgeDays: number
  status: 'Active' | 'Under Review'
  alertLevel: AlertLevel
  openInvestigation: boolean
}

export interface ActivityEvent {
  id: string
  timestamp: string
  summary: string
  merchant: string
  mandateId: string
  alertLevel: AlertLevel
}

export interface DemoScenario {
  id: 'A' | 'B' | 'C' | 'D' | 'E'
  shortLabel: string
  title: string
  subtitle: string
  mandateId: string
  merchant: string
  amountInr: number
  analysis: AnalyzeResponse
}

export function mapAlertLevelToLabel(level: AlertLevel): RiskCategoryLabel {
  switch (level) {
    case 'normal':
      return 'Safe'
    case 'review':
      return 'Suspicious'
    case 'high_review':
      return 'High Risk'
  }
}
