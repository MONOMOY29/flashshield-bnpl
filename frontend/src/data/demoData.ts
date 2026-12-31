import type {
  ActivityEvent,
  AlertLevel,
  AnalyzeResponse,
  DemoMandate,
  DemoScenario,
} from '../types/mandate'

export const DEMO_MANDATES: DemoMandate[] = [
  {
    id: 'm_501',
    merchant: 'StreamX Media',
    merchantId: 'merch_streamx',
    amountInr: 799,
    baselineInr: 199,
    frequency: 'Monthly',
    nextDebit: '05 Jan 2027',
    previousDebit: '05 Dec 2026',
    mandateAgeDays: 210,
    status: 'Under Review',
    alertLevel: 'high_review',
    openInvestigation: true,
  },
  {
    id: 'm_502',
    merchant: 'CloudVault Pro',
    merchantId: 'merch_cloudvault',
    amountInr: 199,
    baselineInr: 199,
    frequency: 'Monthly',
    nextDebit: '08 Jan 2027',
    previousDebit: '08 Dec 2026',
    mandateAgeDays: 340,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_503',
    merchant: 'FitPulse Club',
    merchantId: 'merch_fitpulse',
    amountInr: 499,
    baselineInr: 499,
    frequency: 'Weekly',
    nextDebit: '02 Jan 2027',
    previousDebit: '30 Dec 2026',
    mandateAgeDays: 45,
    status: 'Under Review',
    alertLevel: 'high_review',
    openInvestigation: true,
  },
  {
    id: 'm_504',
    merchant: 'DailyBasket Plus',
    merchantId: 'merch_dailybasket',
    amountInr: 299,
    baselineInr: 299,
    frequency: 'Monthly',
    nextDebit: '10 Jan 2027',
    previousDebit: '10 Dec 2026',
    mandateAgeDays: 185,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_505',
    merchant: 'ReadSphere',
    merchantId: 'merch_readsphere',
    amountInr: 149,
    baselineInr: 149,
    frequency: 'Monthly',
    nextDebit: '12 Jan 2027',
    previousDebit: '12 Dec 2026',
    mandateAgeDays: 290,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_506',
    merchant: 'NoteSync SaaS',
    merchantId: 'merch_notesync',
    amountInr: 399,
    baselineInr: 249,
    frequency: 'Monthly',
    nextDebit: '06 Jan 2027',
    previousDebit: '06 Dec 2026',
    mandateAgeDays: 260,
    status: 'Under Review',
    alertLevel: 'review',
    openInvestigation: false,
  },
  {
    id: 'm_507',
    merchant: 'TuneWave Audio',
    merchantId: 'merch_tunewave',
    amountInr: 119,
    baselineInr: 119,
    frequency: 'Monthly',
    nextDebit: '14 Jan 2027',
    previousDebit: '14 Dec 2026',
    mandateAgeDays: 410,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_508',
    merchant: 'QuickHost DNS',
    merchantId: 'merch_quickhost',
    amountInr: 299,
    baselineInr: 299,
    frequency: 'Monthly',
    nextDebit: '04 Jan 2027',
    previousDebit: '04 Dec 2026',
    mandateAgeDays: 32,
    status: 'Under Review',
    alertLevel: 'high_review',
    openInvestigation: true,
  },
  {
    id: 'm_509',
    merchant: 'UrbanRide Pass',
    merchantId: 'merch_urbanride',
    amountInr: 350,
    baselineInr: 350,
    frequency: 'Monthly',
    nextDebit: '15 Jan 2027',
    previousDebit: '15 Dec 2026',
    mandateAgeDays: 150,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_510',
    merchant: 'FreshBrew Box',
    merchantId: 'merch_freshbrew',
    amountInr: 549,
    baselineInr: 549,
    frequency: 'Monthly',
    nextDebit: '18 Jan 2027',
    previousDebit: '18 Dec 2026',
    mandateAgeDays: 220,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_511',
    merchant: 'PixelForge Studio',
    merchantId: 'merch_pixelforge',
    amountInr: 649,
    baselineInr: 499,
    frequency: 'Monthly',
    nextDebit: '09 Jan 2027',
    previousDebit: '09 Dec 2026',
    mandateAgeDays: 195,
    status: 'Under Review',
    alertLevel: 'review',
    openInvestigation: true,
  },
  {
    id: 'm_512',
    merchant: 'EduSpark Labs',
    merchantId: 'merch_eduspark',
    amountInr: 299,
    baselineInr: 299,
    frequency: 'Monthly',
    nextDebit: '20 Jan 2027',
    previousDebit: '20 Dec 2026',
    mandateAgeDays: 380,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_513',
    merchant: 'HomeCare Shield',
    merchantId: 'merch_homecare',
    amountInr: 450,
    baselineInr: 450,
    frequency: 'Quarterly',
    nextDebit: '01 Feb 2027',
    previousDebit: '01 Nov 2026',
    mandateAgeDays: 540,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_514',
    merchant: 'MealCraft Weekly',
    merchantId: 'merch_mealcraft',
    amountInr: 399,
    baselineInr: 399,
    frequency: 'Weekly',
    nextDebit: '03 Jan 2027',
    previousDebit: '27 Dec 2026',
    mandateAgeDays: 112,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_515',
    merchant: 'CodeNest Pro',
    merchantId: 'merch_codenest',
    amountInr: 749,
    baselineInr: 749,
    frequency: 'Monthly',
    nextDebit: '22 Jan 2027',
    previousDebit: '22 Dec 2026',
    mandateAgeDays: 305,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_516',
    merchant: 'GreenVolt EV',
    merchantId: 'merch_greenvolt',
    amountInr: 999,
    baselineInr: 999,
    frequency: 'Monthly',
    nextDebit: '25 Jan 2027',
    previousDebit: '25 Dec 2026',
    mandateAgeDays: 140,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_517',
    merchant: 'PetJoy Care',
    merchantId: 'merch_petjoy',
    amountInr: 259,
    baselineInr: 199,
    frequency: 'Monthly',
    nextDebit: '11 Jan 2027',
    previousDebit: '11 Dec 2026',
    mandateAgeDays: 275,
    status: 'Under Review',
    alertLevel: 'review',
    openInvestigation: false,
  },
  {
    id: 'm_518',
    merchant: 'DocuSignet',
    merchantId: 'merch_docusignet',
    amountInr: 349,
    baselineInr: 349,
    frequency: 'Monthly',
    nextDebit: '27 Jan 2027',
    previousDebit: '27 Dec 2026',
    mandateAgeDays: 425,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_519',
    merchant: 'FocusFlow App',
    merchantId: 'merch_focusflow',
    amountInr: 99,
    baselineInr: 99,
    frequency: 'Monthly',
    nextDebit: '28 Jan 2027',
    previousDebit: '28 Dec 2026',
    mandateAgeDays: 165,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
  {
    id: 'm_520',
    merchant: 'CineVault HD',
    merchantId: 'merch_cinevault',
    amountInr: 499,
    baselineInr: 499,
    frequency: 'Monthly',
    nextDebit: '29 Jan 2027',
    previousDebit: '29 Dec 2026',
    mandateAgeDays: 250,
    status: 'Active',
    alertLevel: 'normal',
    openInvestigation: false,
  },
]

export function getDashboardMetrics(mandates: DemoMandate[]) {
  const total = mandates.length
  const safeCount = mandates.filter((m) => m.alertLevel === 'normal').length
  const suspiciousCount = mandates.filter((m) => m.alertLevel === 'review').length
  const highRiskCount = mandates.filter((m) => m.alertLevel === 'high_review').length
  const suspiciousTotal = suspiciousCount + highRiskCount
  const openInvestigations = mandates.filter((m) => m.openInvestigation).length

  const pct = (count: number) => (total === 0 ? 0 : Math.round((count / total) * 1000) / 10)

  return {
    totalMandates: total,
    suspiciousPatterns: suspiciousTotal,
    normalActivity: safeCount,
    openInvestigations,
    atRiskPercent: pct(suspiciousTotal),
    distribution: [
      {
        name: 'Safe' as const,
        count: safeCount,
        percentage: pct(safeCount),
        colorVar: 'var(--color-status-success)',
      },
      {
        name: 'Suspicious' as const,
        count: suspiciousCount,
        percentage: pct(suspiciousCount),
        colorVar: 'var(--color-status-warning)',
      },
      {
        name: 'High Risk' as const,
        count: highRiskCount,
        percentage: pct(highRiskCount),
        colorVar: 'var(--color-status-danger)',
      },
    ],
  }
}

export const DEMO_RECENT_ACTIVITY: ActivityEvent[] = [
  {
    id: 'act_1',
    timestamp: '2 mins ago',
    summary: 'Amount jump flagged for human review (₹799 vs ₹199 baseline)',
    merchant: 'StreamX Media',
    mandateId: 'm_501',
    alertLevel: 'high_review',
  },
  {
    id: 'act_2',
    timestamp: '9 mins ago',
    summary: 'Burst debit cadence detected outside weekly interval',
    merchant: 'FitPulse Club',
    mandateId: 'm_503',
    alertLevel: 'high_review',
  },
  {
    id: 'act_3',
    timestamp: '24 mins ago',
    summary: 'Plan tier uplift detected with benign merchant history',
    merchant: 'NoteSync SaaS',
    mandateId: 'm_506',
    alertLevel: 'review',
  },
  {
    id: 'act_4',
    timestamp: '41 mins ago',
    summary: 'Recurring monthly debit matched ₹199 baseline',
    merchant: 'CloudVault Pro',
    mandateId: 'm_502',
    alertLevel: 'normal',
  },
]

function getMandateSnapshot(mandateId: string) {
  const m = DEMO_MANDATES.find((item) => item.id === mandateId)
  if (!m) {
    throw new Error(`Missing demo mandate: ${mandateId}`)
  }
  return {
    mandateId: m.id,
    merchant: m.merchant,
    amountInr: m.amountInr,
  }
}

export const DEMO_SCENARIOS: DemoScenario[] = [
  {
    id: 'A',
    shortLabel: 'Scenario A · Normal',
    title: 'Normal (steady ₹199)',
    subtitle: 'Stable recurring amount matching the historical mandate baseline.',
    ...getMandateSnapshot('m_502'),
    analysis: {
      alert_level: 'normal',
      risk_score: 0.08,
      confidence: 0.94,
      reason_codes: [
        'Debit of ₹199 matches the established monthly mandate baseline',
      ],
      counter_evidence: [
        'Consistent billing interval with no unexpected changes',
      ],
      suggested_action: 'No alert raised; log routine recurring debit',
      requires_human_approval: false,
      recovery_ring_eligible: false,
    },
  },
  {
    id: 'B',
    shortLabel: 'Scenario B · Amount Change',
    title: 'Amount Change (₹199 to ₹799)',
    subtitle: 'Sudden +301% debit jump compared to the established ₹199 baseline.',
    ...getMandateSnapshot('m_501'),
    analysis: {
      alert_level: 'high_review',
      risk_score: 0.78,
      confidence: 0.86,
      reason_codes: [
        'Amount jump: ₹799 debit vs ₹199 historical mandate baseline (+301%)',
      ],
      counter_evidence: [
        'Debit occurred on the expected monthly billing date',
      ],
      suggested_action:
        'Review the ₹199 to ₹799 amount jump with the user before taking any action',
      requires_human_approval: true,
      recovery_ring_eligible: false,
    },
  },
  {
    id: 'C',
    shortLabel: 'Scenario C · Frequency Shift',
    title: 'Frequency Shift (burst debits)',
    subtitle: 'Multiple debit attempts compressed into a short cadence window.',
    ...getMandateSnapshot('m_503'),
    analysis: {
      alert_level: 'high_review',
      risk_score: 0.75,
      confidence: 0.84,
      reason_codes: [
        'Cadence shift: 3 burst debit attempts within 48 hours vs 7-day mandate interval',
      ],
      counter_evidence: [
        'Each debit attempt remained at the ₹499 mandate amount',
      ],
      suggested_action:
        'Review the burst debit cadence and confirm whether repeated charges were expected',
      requires_human_approval: true,
      recovery_ring_eligible: false,
    },
  },
  {
    id: 'D',
    shortLabel: 'Scenario D · Linked Incident',
    title: 'Linked Incident (shared payee)',
    subtitle: 'Payee identifier overlaps with multiple synthetic complaint records.',
    ...getMandateSnapshot('m_508'),
    analysis: {
      alert_level: 'high_review',
      risk_score: 0.86,
      confidence: 0.9,
      reason_codes: [
        'Shared downstream payee identifier linked to 3 synthetic complaints',
      ],
      counter_evidence: [
        'Prior mandate debit settled without a user dispute',
      ],
      suggested_action:
        'Prepare a human-approved Recovery Ring evidence packet for the linked payee',
      requires_human_approval: true,
      recovery_ring_eligible: true,
    },
  },
  {
    id: 'E',
    shortLabel: 'Scenario E · False Positive',
    title: 'False Positive (benign merchant)',
    subtitle: 'Minor billing variation offset by benign merchant history.',
    ...getMandateSnapshot('m_506'),
    analysis: {
      alert_level: 'review',
      risk_score: 0.36,
      confidence: 0.78,
      reason_codes: [
        'Minor billing variation flagged for informational review without accusation',
      ],
      counter_evidence: [
        'Merchant active for >180 days with 42 unrelated small-value payers',
        'No shared complaint links or burst debit activity',
      ],
      suggested_action:
        'Keep under routine observation; no accusation or escalation needed',
      requires_human_approval: false,
      recovery_ring_eligible: false,
    },
  },
]

export interface DebitHistoryEntry {
  id: string
  date: string
  amountInr: number
  status: 'Settled' | 'Flagged for Review'
  note: string
}

const MONTHS = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
] as const

function parseDemoDate(dateStr: string): Date {
  const [dayStr, monthStr, yearStr] = dateStr.split(' ')
  const day = Number(dayStr)
  const monthIdx = MONTHS.indexOf(monthStr as (typeof MONTHS)[number])
  const year = Number(yearStr)
  return new Date(Date.UTC(year, monthIdx >= 0 ? monthIdx : 0, day || 1))
}

function formatDemoDate(date: Date): string {
  const day = String(date.getUTCDate()).padStart(2, '0')
  const month = MONTHS[date.getUTCMonth()]
  const year = date.getUTCFullYear()
  return `${day} ${month} ${year}`
}

function stepDateBack(
  baseDateStr: string,
  frequency: DemoMandate['frequency'],
  cyclesBack: number,
): string {
  const base = parseDemoDate(baseDateStr)
  if (frequency === 'Weekly') {
    const shifted = new Date(base.getTime())
    shifted.setUTCDate(shifted.getUTCDate() - 7 * cyclesBack)
    return formatDemoDate(shifted)
  }

  const monthsBack = frequency === 'Quarterly' ? 3 * cyclesBack : cyclesBack
  const targetYear = base.getUTCFullYear()
  const targetMonth = base.getUTCMonth() - monthsBack
  const lastDayOfTargetMonth = new Date(
    Date.UTC(targetYear, targetMonth + 1, 0),
  ).getUTCDate()
  const clampedDay = Math.min(base.getUTCDate(), lastDayOfTargetMonth)
  return formatDemoDate(new Date(Date.UTC(targetYear, targetMonth, clampedDay)))
}

export function getMandateDebitHistory(mandate: DemoMandate): DebitHistoryEntry[] {
  const hasAmountChange = mandate.amountInr !== mandate.baselineInr
  const isBurstScenario = mandate.id === 'm_503'
  const prevCycle1 = stepDateBack(mandate.previousDebit, mandate.frequency, 1)
  const prevCycle2 = stepDateBack(mandate.previousDebit, mandate.frequency, 2)

  const entries: DebitHistoryEntry[] = [
    {
      id: `${mandate.id}_d1`,
      date: mandate.previousDebit,
      amountInr: mandate.amountInr,
      status: mandate.alertLevel === 'normal' ? 'Settled' : 'Flagged for Review',
      note: hasAmountChange
        ? `Amount changed from ₹${mandate.baselineInr} baseline to ₹${mandate.amountInr}`
        : isBurstScenario
          ? 'Off-schedule burst debit attempt within 48h window'
          : `Matched ₹${mandate.baselineInr} ${mandate.frequency.toLowerCase()} baseline`,
    },
    {
      id: `${mandate.id}_d2`,
      date: prevCycle1,
      amountInr: mandate.baselineInr,
      status: 'Settled',
      note: `Routine ${mandate.frequency.toLowerCase()} debit at ₹${mandate.baselineInr} baseline`,
    },
    {
      id: `${mandate.id}_d3`,
      date: prevCycle2,
      amountInr: mandate.baselineInr,
      status: 'Settled',
      note: `Routine ${mandate.frequency.toLowerCase()} debit at ₹${mandate.baselineInr} baseline`,
    },
  ]

  return entries
}

export interface MandateInvestigationData {
  mandate: DemoMandate
  scenario?: DemoScenario
  analysis: AnalyzeResponse
  detectionCategory: string
  missingData: string[]
}

export function getMandateInvestigation(
  mandateId?: string | null,
  scenarioId?: string | null,
): MandateInvestigationData {
  const matchedScenario = scenarioId
    ? DEMO_SCENARIOS.find((s) => s.id === scenarioId)
    : mandateId
      ? DEMO_SCENARIOS.find((s) => s.mandateId === mandateId)
      : undefined

  const targetMandateId = matchedScenario?.mandateId ?? mandateId ?? 'm_501'
  const mandate =
    DEMO_MANDATES.find((m) => m.id === targetMandateId) ?? DEMO_MANDATES[0]

  const scenarioForMandate =
    matchedScenario ?? DEMO_SCENARIOS.find((s) => s.mandateId === mandate.id)

  if (scenarioForMandate) {
    const categoryMap: Record<DemoScenario['id'], string> = {
      A: 'Baseline Match',
      B: 'Amount Deviation',
      C: 'Cadence / Frequency Shift',
      D: 'Entity / Payee Linkage',
      E: 'Informational Review (Benign Counter-Evidence)',
    }

    return {
      mandate,
      scenario: scenarioForMandate,
      analysis: scenarioForMandate.analysis,
      detectionCategory: categoryMap[scenarioForMandate.id],
      missingData: [
        'Live NPCI/bank mandate registry and real-time UTR settlement logs are unavailable in this prototype.',
        'Merchant KYC registration and external dispute feed are represented with synthetic DEMO DATA.',
      ],
    }
  }

  const diffPct =
    mandate.baselineInr > 0
      ? Math.round(((mandate.amountInr - mandate.baselineInr) / mandate.baselineInr) * 100)
      : 0

  const analysis: AnalyzeResponse =
    mandate.alertLevel === 'normal'
      ? {
          alert_level: 'normal',
          risk_score: 0.1,
          confidence: 0.92,
          reason_codes: [
            `Debit of ₹${mandate.amountInr} matches established ₹${mandate.baselineInr} ${mandate.frequency.toLowerCase()} baseline`,
          ],
          counter_evidence: [
            `Mandate active for ${mandate.mandateAgeDays} days with consistent debit history`,
          ],
          suggested_action: 'No review required; continue routine baseline monitoring',
          requires_human_approval: false,
          recovery_ring_eligible: false,
        }
      : {
          alert_level: mandate.alertLevel,
          risk_score: mandate.alertLevel === 'high_review' ? 0.76 : 0.42,
          confidence: 0.8,
          reason_codes: [
            diffPct !== 0
              ? `Amount deviation: ₹${mandate.amountInr} vs ₹${mandate.baselineInr} baseline (${diffPct > 0 ? '+' : ''}${diffPct}%)`
              : `Review flag raised on ${mandate.frequency.toLowerCase()} mandate`,
          ],
          counter_evidence: [
            `Mandate active for ${mandate.mandateAgeDays} days in synthetic registry`,
          ],
          suggested_action:
            mandate.alertLevel === 'high_review'
              ? 'Review mandate details with user before taking any escalation step'
              : 'Keep under informational observation; no automatic action taken',
          requires_human_approval: mandate.alertLevel === 'high_review',
          recovery_ring_eligible: false,
        }

  return {
    mandate,
    analysis,
    detectionCategory:
      mandate.alertLevel === 'normal' ? 'Baseline Match' : 'Amount / Pattern Review',
    missingData: [
      'Live NPCI/bank mandate registry and real-time UTR settlement logs are unavailable in this prototype.',
      'Merchant KYC registration and external dispute feed are represented with synthetic DEMO DATA.',
    ],
  }
}

export interface TimelineEventItem {
  id: string
  date: string
  type:
    | 'Mandate Created'
    | 'Recurring Debit'
    | 'Amount Change'
    | 'Frequency Shift'
    | 'Alert Flagged'
    | 'Investigation Opened'
    | 'Case Updated'
  merchant: string
  mandateId: string
  amountInr?: number
  alertLevel: AlertLevel
  summary: string
  details: string
}

export function getTimelineEvents(): TimelineEventItem[] {
  const events: TimelineEventItem[] = []

  for (const m of DEMO_MANDATES) {
    const inv = getMandateInvestigation(m.id)
    const history = getMandateDebitHistory(m)
    const prior = history[1]

    if (m.id === 'm_501') {
      events.push({
        id: `tl_${m.id}_alert`,
        date: m.previousDebit,
        type: 'Amount Change',
        merchant: m.merchant,
        mandateId: m.id,
        amountInr: m.amountInr,
        alertLevel: m.alertLevel,
        summary: `Debit jumped from ₹${m.baselineInr} baseline to ₹${m.amountInr} (+301%)`,
        details: `${inv.analysis.reason_codes[0]}. Counter-evidence: ${inv.analysis.counter_evidence[0]}.`,
      })
    } else if (m.id === 'm_503') {
      events.push({
        id: `tl_${m.id}_alert`,
        date: m.previousDebit,
        type: 'Frequency Shift',
        merchant: m.merchant,
        mandateId: m.id,
        amountInr: m.amountInr,
        alertLevel: m.alertLevel,
        summary: `3 burst debit attempts within 48 hours vs 7-day cadence`,
        details: `${inv.analysis.reason_codes[0]}. Counter-evidence: ${inv.analysis.counter_evidence[0]}.`,
      })
    } else if (m.id === 'm_508') {
      events.push({
        id: `tl_${m.id}_alert`,
        date: m.previousDebit,
        type: 'Alert Flagged',
        merchant: m.merchant,
        mandateId: m.id,
        amountInr: m.amountInr,
        alertLevel: m.alertLevel,
        summary: `Shared downstream payee linked to 3 synthetic complaints`,
        details: `${inv.analysis.reason_codes[0]}. Eligible for human-approved Recovery Ring evidence packet.`,
      })
    } else if (m.alertLevel !== 'normal') {
      events.push({
        id: `tl_${m.id}_alert`,
        date: m.previousDebit,
        type: m.openInvestigation ? 'Investigation Opened' : 'Alert Flagged',
        merchant: m.merchant,
        mandateId: m.id,
        amountInr: m.amountInr,
        alertLevel: m.alertLevel,
        summary: inv.analysis.reason_codes[0],
        details: `Baseline ₹${m.baselineInr} (${m.frequency}). ${inv.analysis.counter_evidence[0]}.`,
      })
    } else {
      events.push({
        id: `tl_${m.id}_debit`,
        date: m.previousDebit,
        type: 'Recurring Debit',
        merchant: m.merchant,
        mandateId: m.id,
        amountInr: m.amountInr,
        alertLevel: 'normal',
        summary: `Routine ${m.frequency.toLowerCase()} debit matched ₹${m.baselineInr} baseline`,
        details: `Mandate age ${m.mandateAgeDays} days. Next scheduled debit: ${m.nextDebit}.`,
      })
    }

    if (prior) {
      events.push({
        id: `tl_${m.id}_prior`,
        date: prior.date,
        type: 'Recurring Debit',
        merchant: m.merchant,
        mandateId: m.id,
        amountInr: prior.amountInr,
        alertLevel: 'normal',
        summary: prior.note,
        details: `Prior settled cycle for ${m.merchant} (${m.id}) at ₹${m.baselineInr} baseline.`,
      })
    }
  }

  return events.sort((a, b) => {
    const timeDiff = parseDemoDate(b.date).getTime() - parseDemoDate(a.date).getTime()
    if (timeDiff !== 0) return timeDiff
    return a.mandateId.localeCompare(b.mandateId)
  })
}

export interface ApprovalCaseItem {
  caseId: string
  mandate: DemoMandate
  analysis: AnalyzeResponse
  detectionCategory: string
  proposedAction: string
}

export function getApprovalCases(): ApprovalCaseItem[] {
  return DEMO_MANDATES.map((m) => {
    const inv = getMandateInvestigation(m.id)
    return {
      caseId: `CASE-${m.id.replace('m_', '')}`,
      mandate: m,
      analysis: inv.analysis,
      detectionCategory: inv.detectionCategory,
      proposedAction: inv.analysis.suggested_action,
    }
  }).filter((item) => item.analysis.requires_human_approval)
}

export interface RecoveryChecklistItem {
  id: string
  label: string
  provenance: 'Verified' | 'Inferred' | 'Synthetic' | 'Unavailable'
  detail: string
}

export interface RecoveryCaseItem {
  caseId: string
  mandate: DemoMandate
  analysis: AnalyzeResponse
  checklist: RecoveryChecklistItem[]
}

export function getRecoveryEligibleCases(): RecoveryCaseItem[] {
  return DEMO_MANDATES.map((m) => {
    const inv = getMandateInvestigation(m.id)
    const checklist: RecoveryChecklistItem[] = [
      {
        id: `${m.id}_chk_1`,
        label: 'Mandate & amount baseline record',
        provenance: 'Synthetic',
        detail: `${m.merchant} (${m.id}) · ₹${m.amountInr} ${m.frequency.toLowerCase()}`,
      },
      {
        id: `${m.id}_chk_2`,
        label: 'Shared downstream payee cluster match',
        provenance: 'Inferred',
        detail: inv.analysis.reason_codes[0],
      },
      {
        id: `${m.id}_chk_3`,
        label: 'Counter-evidence & prior settlement check',
        provenance: 'Synthetic',
        detail: inv.analysis.counter_evidence[0],
      },
      {
        id: `${m.id}_chk_4`,
        label: 'Bank UTR verification & NPCI reference',
        provenance: 'Unavailable',
        detail: 'Live bank/NPCI UTR lookup is not connected in this prototype.',
      },
    ]

    return {
      caseId: `REC-${m.id.replace('m_', '')}`,
      mandate: m,
      analysis: inv.analysis,
      checklist,
    }
  }).filter((item) => item.analysis.recovery_ring_eligible)
}

export interface CategoryCount {
  category: string
  count: number
}

export interface MandateDebitPoint {
  date: string
  amountInr: number
  status: 'Settled' | 'Flagged for Review'
}

export function getMandateDebitSeries(mandateId: string): MandateDebitPoint[] {
  const mandate =
    DEMO_MANDATES.find((m) => m.id === mandateId) ?? DEMO_MANDATES[0]
  return getMandateDebitHistory(mandate)
    .slice()
    .reverse()
    .map((entry) => ({
      date: entry.date,
      amountInr: entry.amountInr,
      status: entry.status,
    }))
}

export function getAnalyticsData() {
  const metrics = getDashboardMetrics(DEMO_MANDATES)

  const categoryCountsMap = new Map<string, number>()
  for (const m of DEMO_MANDATES) {
    const { detectionCategory } = getMandateInvestigation(m.id)
    if (detectionCategory === 'Baseline Match') continue
    categoryCountsMap.set(
      detectionCategory,
      (categoryCountsMap.get(detectionCategory) ?? 0) + 1,
    )
  }
  const anomalyCategories: CategoryCount[] = Array.from(
    categoryCountsMap.entries(),
  ).map(([category, count]) => ({ category, count }))

  return {
    metrics,
    anomalyCategories,
  }
}
