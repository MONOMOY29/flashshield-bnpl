import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthProvider'
import type { ConsentSettings } from '../context/ConsentProvider'
import { DEMO_MANDATES } from '../data/demoData'
import {
  analyzeMandate,
  ApiStatusError,
  type AnalyzeRequest,
} from '../services/api'
import type { AnalyzeResponse } from '../types/mandate'

interface UseAnalyzeParams {
  mandateId: string
  amountInr: number
  consent: ConsentSettings
  fallback: AnalyzeResponse
  enabled?: boolean
}

export type AnalyzeSource = 'live' | 'auth_required' | 'offline'

export interface UseAnalyzeResult {
  analysis: AnalyzeResponse
  source: AnalyzeSource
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
  const { accessToken, clearSession } = useAuth()
  const [liveAnalysis, setLiveAnalysis] = useState<AnalyzeResponse | null>(null)
  const [source, setSource] = useState<AnalyzeSource>(
    accessToken ? 'offline' : 'auth_required',
  )
  const [isLoading, setIsLoading] = useState(false)
  const [retryToken, setRetryToken] = useState(0)

  useEffect(() => {
    if (!enabled) {
      setLiveAnalysis(null)
      setIsLoading(false)
      return
    }

    if (!accessToken) {
      setLiveAnalysis(null)
      setSource('auth_required')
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

    analyzeMandate(payload, accessToken)
      .then((result) => {
        if (!cancelled) {
          setLiveAnalysis(result)
          setSource('live')
          setIsLoading(false)
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setLiveAnalysis(null)
          if (err instanceof ApiStatusError && err.status === 401) {
            clearSession()
            setSource('auth_required')
          } else {
            setSource('offline')
          }
          setIsLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [
    enabled,
    accessToken,
    clearSession,
    mandateId,
    amountInr,
    consent.trace,
    consent.share,
    consent.link,
    retryToken,
  ])

  return {
    analysis: liveAnalysis ?? fallback,
    source,
    isLoading,
    retry: () => setRetryToken((prev) => prev + 1),
  }
}
