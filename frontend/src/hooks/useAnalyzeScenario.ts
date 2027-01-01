import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthProvider'
import type { ConsentSettings } from '../context/ConsentProvider'
import { DEMO_MANDATES } from '../data/demoData'
import {
  analyzeMandate,
  ApiError,
  getAnalyzePresets,
  type BackendAnalyzeResponse,
  type BackendDecision,
  type MandateEventInput,
} from '../services/api'
import type { AlertLevel, AnalyzeResponse } from '../types/mandate'

const SCENARIO_TO_PRESET_KEY: Record<string, string> = {
  A: 'A_normal',
  B: 'B_amount_change',
  C: 'C_frequency_shift',
  D: 'D_linked_incident',
  E: 'E_false_positive',
}

function mapDecisionToAlertLevel(decision: BackendDecision): AlertLevel {
  if (decision === 'high_priority_review') return 'high_review'
  if (decision === 'review') return 'review'
  return 'normal'
}

function mapBackendToUiAnalysis(
  resp: BackendAnalyzeResponse,
  fallback: AnalyzeResponse,
): AnalyzeResponse {
  const det = resp.detection
  return {
    alert_level: mapDecisionToAlertLevel(det.decision),
    risk_score: det.risk_score,
    confidence: det.confidence_score,
    reason_codes:
      det.signals.length > 0 ? det.signals : ['No suspicious behavioral signals triggered'],
    counter_evidence:
      det.counter_evidence.length > 0
        ? det.counter_evidence
        : fallback.counter_evidence,
    suggested_action: det.explanation,
    requires_human_approval: resp.requires_human_approval,
    recovery_ring_eligible: det.escalation_recommended,
  }
}

function buildFallbackEventForMandate(mandateId: string): MandateEventInput {
  const mandate = DEMO_MANDATES.find((m) => m.id === mandateId)
  return {
    mandate_id: mandate?.id ?? mandateId,
    merchant_id: mandate?.merchantId ?? 'MRC-UNKNOWN',
    merchant_name: mandate?.merchant ?? 'Unknown Merchant',
    debit_amount: mandate?.amountInr ?? 199,
    baseline_amount: mandate?.baselineInr ?? null,
    cadence: (mandate?.frequency ?? 'monthly').toLowerCase(),
    debits_last_24h: mandateId === 'm_503' ? 4 : 1,
    retry_count: mandateId === 'm_503' ? 4 : 0,
    payee_metadata_changed: mandateId === 'm_501',
    merchant_verified_benign: mandateId === 'm_506',
    prior_user_notice: mandateId === 'm_506',
    utr_number: `UTR20270101${mandateId.replace(/[^0-9]/g, '').padStart(4, '0')}`,
    debit_timestamp: '2027-01-03T18:30:00Z',
    shared_payees: mandateId === 'm_508' ? ['collect-ring-07@upi'] : [],
    linked_urls:
      mandateId === 'm_508' ? ['https://renew-fast.example/mandate'] : [],
    related_mandates: mandateId === 'm_508' ? ['MND-8821', 'MND-8840'] : [],
  }
}

interface UseAnalyzeParams {
  scenarioId?: 'A' | 'B' | 'C' | 'D' | 'E'
  mandateId: string
  consent: ConsentSettings
  fallback: AnalyzeResponse
  enabled?: boolean
}

export interface UseAnalyzeResult {
  analysis: AnalyzeResponse
  backendResult: BackendAnalyzeResponse | null
  source: 'live' | 'fallback'
  isLoading: boolean
  error: string | null
  httpStatus: number | null
  retry: () => void
}

export function useAnalyzeScenario({
  scenarioId,
  mandateId,
  consent,
  fallback,
  enabled = true,
}: UseAnalyzeParams): UseAnalyzeResult {
  const { token, signOut } = useAuth()
  const [backendResult, setBackendResult] = useState<BackendAnalyzeResponse | null>(
    null,
  )
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [httpStatus, setHttpStatus] = useState<number | null>(null)
  const [retryToken, setRetryToken] = useState(0)

  useEffect(() => {
    if (!enabled || !token) {
      setBackendResult(null)
      setIsLoading(false)
      setError(null)
      setHttpStatus(token ? null : 401)
      return
    }

    const activeToken = token
    let cancelled = false

    async function run() {
      setIsLoading(true)
      setError(null)
      setHttpStatus(null)

      try {
        let eventPayload: MandateEventInput | null = null
        const presetKey = scenarioId ? SCENARIO_TO_PRESET_KEY[scenarioId] : undefined
        if (presetKey) {
          const presets = await getAnalyzePresets(activeToken)
          if (presets[presetKey]?.event) {
            eventPayload = presets[presetKey].event
          }
        }
        if (!eventPayload) {
          eventPayload = buildFallbackEventForMandate(mandateId)
        }

        const res = await analyzeMandate(activeToken, {
          event: eventPayload,
          consent: {
            trace: consent.trace,
            share: consent.share,
            link: consent.link,
          },
        })
        if (!cancelled) {
          setBackendResult(res)
          setIsLoading(false)
        }
      } catch (err) {
        if (cancelled) return
        setBackendResult(null)
        setIsLoading(false)
        if (err instanceof ApiError) {
          setHttpStatus(err.status)
          setError(err.detail)
          if (err.status === 401) {
            signOut()
          }
        } else if (err instanceof Error) {
          setError(err.message)
        } else {
          setError('Backend unreachable; showing static demo data.')
        }
      }
    }

    void run()

    return () => {
      cancelled = true
    }
  }, [
    enabled,
    token,
    scenarioId,
    mandateId,
    consent.trace,
    consent.share,
    consent.link,
    retryToken,
    signOut,
  ])

  return {
    analysis: backendResult
      ? mapBackendToUiAnalysis(backendResult, fallback)
      : fallback,
    backendResult,
    source: backendResult ? 'live' : 'fallback',
    isLoading,
    error,
    httpStatus,
    retry: () => setRetryToken((prev) => prev + 1),
  }
}
