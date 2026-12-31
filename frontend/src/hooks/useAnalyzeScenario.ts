import { useEffect, useState } from 'react'
import type { ConsentSettings } from '../context/ConsentProvider'
import { DEMO_MANDATES } from '../data/demoData'
import { analyzeMandate, type AnalyzeRequest } from '../services/api'
import type { AnalyzeResponse } from '../types/mandate'

interface UseAnalyzeParams {
  mandateId: string
  amountInr: number
  consent: ConsentSettings
  fallback: AnalyzeResponse
  enabled?: boolean
}

export interface UseAnalyzeResult {
  analysis: AnalyzeResponse
  source: 'live' | 'fallback'
  isLoading: boolean
  retry: () => void
}

export function useAnalyzeScenario({
  mandateId,
  amountInr,
  consent,
  fallback,
  enabled = true,
}: UseAnalyzeParams): UseAnalyzeResult {
  const [liveAnalysis, setLiveAnalysis] = useState<AnalyzeResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [retryToken, setRetryToken] = useState(0)

  useEffect(() => {
    if (!enabled) {
      setLiveAnalysis(null)
      setIsLoading(false)
      return
    }

    let cancelled = false
    const mandate = DEMO_MANDATES.find((m) => m.id === mandateId)
    const payload: AnalyzeRequest = {
      user_id: 'u_101',
      mandate_id: mandateId,
      merchant_id: mandate?.merchantId ?? 'merch_unknown',
      amount_inr: amountInr,
      timestamp: '2027-01-03T18:30:00Z',
      consent: {
        trace: consent.trace,
        share: consent.share,
        link: consent.link,
      },
    }

    setIsLoading(true)

    analyzeMandate(payload)
      .then((result) => {
        if (!cancelled) {
          setLiveAnalysis(result)
          setIsLoading(false)
        }
      })
      .catch(() => {
        if (!cancelled) {
          setLiveAnalysis(null)
          setIsLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [
    enabled,
    mandateId,
    amountInr,
    consent.trace,
    consent.share,
    consent.link,
    retryToken,
  ])

  return {
    analysis: liveAnalysis ?? fallback,
    source: liveAnalysis ? 'live' : 'fallback',
    isLoading,
    retry: () => setRetryToken((prev) => prev + 1),
  }
}
