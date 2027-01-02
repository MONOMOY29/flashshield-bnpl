import type { ConsentSettings } from '../context/ConsentProvider'
import type {
  AlertLevel,
  AnalyzeDecision,
  AnalyzeResponse,
  BillCategory,
} from '../types/mandate'

const DEFAULT_BASE_URL = 'http://localhost:8000'
const REQUEST_TIMEOUT_MS = 4000

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL
  const raw =
    typeof configured === 'string' && configured.trim().length > 0
      ? configured.trim()
      : DEFAULT_BASE_URL
  return raw.replace(/\/+$/, '')
}

export interface AnalyzeRequest {
  user_id: string
  mandate_id: string
  merchant_id: string
  amount_inr: number
  timestamp: string
  consent: ConsentSettings
  trial_amount_inr?: number | null
  agreed_amount_inr?: number | null
  bill_category?: BillCategory
  retry_attempt?: number
  last_salary_credit_at?: string | null
  merchant_name?: string
  scenario_tag?: string
}

export interface AnalyzePreset {
  id: string
  label?: string
  payload: Partial<AnalyzeRequest>
}

export interface HealthResponse {
  status: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type?: string
}

export class ApiStatusError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiStatusError'
    this.status = status
  }
}

function isValidAlertLevel(value: unknown): value is AlertLevel {
  return value === 'normal' || value === 'review' || value === 'high_review'
}

export function isValidDecision(value: unknown): value is AnalyzeDecision {
  return (
    value === 'allow' ||
    value === 'hold_for_approval' ||
    value === 'recommend_decline'
  )
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === 'string')
}

export function isValidAnalyzeResponse(data: unknown): data is AnalyzeResponse {
  if (!data || typeof data !== 'object') return false
  const record = data as Record<string, unknown>

  return (
    isValidAlertLevel(record.alert_level) &&
    typeof record.risk_score === 'number' &&
    Number.isFinite(record.risk_score) &&
    typeof record.confidence === 'number' &&
    Number.isFinite(record.confidence) &&
    isStringArray(record.reason_codes) &&
    isStringArray(record.counter_evidence) &&
    typeof record.suggested_action === 'string' &&
    typeof record.requires_human_approval === 'boolean' &&
    typeof record.recovery_ring_eligible === 'boolean'
  )
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<Response> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(url, { ...options, signal: controller.signal })
  } finally {
    window.clearTimeout(timer)
  }
}

export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetchWithTimeout(`${getApiBaseUrl()}/health`, {
    method: 'GET',
  })
  if (!res.ok) {
    throw new Error(`Health check failed with status ${res.status}`)
  }
  const data: unknown = await res.json()
  if (
    !data ||
    typeof data !== 'object' ||
    (data as Record<string, unknown>).status !== 'ok'
  ) {
    throw new Error('Invalid /health response payload')
  }
  return data as HealthResponse
}

export async function login(payload: LoginRequest): Promise<LoginResponse> {
  const res = await fetchWithTimeout(`${getApiBaseUrl()}/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  if (!res.ok) {
    throw new ApiStatusError(
      res.status === 401
        ? 'Invalid username or password.'
        : `Login failed with status ${res.status}`,
      res.status,
    )
  }

  const data: unknown = await res.json()
  if (
    !data ||
    typeof data !== 'object' ||
    typeof (data as Record<string, unknown>).access_token !== 'string' ||
    !(data as Record<string, unknown>).access_token
  ) {
    throw new Error('Invalid /auth/login response payload')
  }

  return data as LoginResponse
}

export async function fetchAnalyzePresets(
  accessToken: string,
): Promise<Record<string, Partial<AnalyzeRequest>>> {
  const res = await fetchWithTimeout(`${getApiBaseUrl()}/analyze/presets`, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  })

  if (!res.ok) {
    throw new ApiStatusError(
      `Presets request failed with status ${res.status}`,
      res.status,
    )
  }

  const data: unknown = await res.json()
  if (!data || typeof data !== 'object') {
    throw new Error('Invalid /analyze/presets response')
  }

  const normalized: Record<string, Partial<AnalyzeRequest>> = {}
  const record = data as Record<string, unknown>

  if (Array.isArray(record.presets)) {
    for (const item of record.presets) {
      if (item && typeof item === 'object') {
        const obj = item as Record<string, unknown>
        const key =
          typeof obj.id === 'string'
            ? obj.id
            : typeof obj.preset_id === 'string'
              ? obj.preset_id
              : null
        const payload =
          obj.payload && typeof obj.payload === 'object'
            ? (obj.payload as Partial<AnalyzeRequest>)
            : (obj as Partial<AnalyzeRequest>)
        if (key) normalized[key] = payload
      }
    }
    return normalized
  }

  for (const [key, val] of Object.entries(record)) {
    if (val && typeof val === 'object') {
      const obj = val as Record<string, unknown>
      normalized[key] =
        obj.payload && typeof obj.payload === 'object'
          ? (obj.payload as Partial<AnalyzeRequest>)
          : (obj as Partial<AnalyzeRequest>)
    }
  }
  return normalized
}

export async function analyzeMandate(
  payload: AnalyzeRequest,
  accessToken: string,
): Promise<AnalyzeResponse> {
  const res = await fetchWithTimeout(`${getApiBaseUrl()}/analyze`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  })

  if (!res.ok) {
    throw new ApiStatusError(
      `Analyze request failed with status ${res.status}`,
      res.status,
    )
  }

  const data: unknown = await res.json()
  if (!isValidAnalyzeResponse(data)) {
    throw new Error('Invalid /analyze response shape')
  }

  return data
}
