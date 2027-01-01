import type { ConsentSettings } from '../context/ConsentProvider'

const DEFAULT_BASE_URL = 'http://localhost:8000'
const REQUEST_TIMEOUT_MS = 5000

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL
  const raw =
    typeof configured === 'string' && configured.trim().length > 0
      ? configured.trim()
      : DEFAULT_BASE_URL
  return raw.replace(/\/+$/, '')
}

export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(`HTTP ${status}: ${detail}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export interface LoginRequest {
  username: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  role: string
  username: string
}

export interface MandateEventInput {
  mandate_id: string
  merchant_id: string
  merchant_name: string
  merchant_vpa?: string | null
  merchant_category?: string | null
  scenario_tag?: string | null
  debit_amount: number
  baseline_amount?: number | null
  cadence?: string
  debits_last_24h?: number
  retry_count?: number
  payee_metadata_changed?: boolean
  merchant_verified_benign?: boolean
  prior_user_notice?: boolean
  utr_number?: string | null
  debit_timestamp?: string | null
  recent_debits?: Record<string, unknown>[]
  shared_payees?: string[]
  linked_urls?: string[]
  related_mandates?: string[]
}

export interface BackendAnalyzeRequest {
  event: MandateEventInput
  consent: ConsentSettings
}

export type BackendDecision = 'normal' | 'review' | 'high_priority_review'

export interface BackendDetectionOutput {
  engine: string
  risk_score: number
  confidence_score: number
  decision: BackendDecision
  restraint_applied: boolean
  escalation_recommended: boolean
  signals: string[]
  counter_evidence: string[]
  missing_data_flags: string[]
  entity_graph_signals: string[]
  linked_case_candidates: string[]
  explanation: string
}

export interface ConsentPreview {
  allowed_scopes: string[]
  denied_scopes: string[]
  can_escalate: boolean
  blocked_reason: string | null
  stripped_fields: string[]
}

export interface BackendAnalyzeResponse {
  analysis_id: string
  mandate_id: string
  merchant_id: string
  scenario_tag: string | null
  created_at: string
  detection: BackendDetectionOutput
  consent_preview: ConsentPreview
  requires_human_approval: boolean
  auto_action_taken: boolean
}

export interface DemoPresetEntry {
  label: string
  event: MandateEventInput
  consent: ConsentSettings
}

export interface ApprovalTokenResponse {
  approval_token: string
  analysis_id: string
  expires_at: string
  note: string
}

export interface EscalateRequest {
  analysis_id: string
  approval_token: string
  consent_override?: ConsentSettings | null
  intake_language?: 'en' | 'hi' | 'bn' | 'ta' | 'te' | 'mr'
  reviewer_note?: string | null
}

export interface RecoveryRingResult {
  bridge_mode: string
  recovery_case_ref: string
  intake_language: string
  utr_check: {
    status?: string
    passed?: boolean | null
    utr_number?: string | null
  }
  fifo_trace: {
    status?: string
    traced_amount?: number | null
    hop_count?: number
    hops?: Array<{
      hop: number
      direction: string
      destination: string
      amount: number | null
      timestamp: string
    }>
  }
  recoverability_rank: string
  evidence_packet: Record<string, unknown>
  guardrail_notice: string
}

export interface EscalationResponse {
  escalation_id: string
  analysis_id: string
  recovery_case_ref: string
  status: string
  approved_by_user_id: string
  allowed_scopes: string[]
  denied_scopes: string[]
  stripped_fields: string[]
  scoped_payload: Record<string, unknown>
  recovery_ring: RecoveryRingResult
  created_at: string
}

export interface HealthResponse {
  status: string
  service?: string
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

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown }
    if (typeof body?.detail === 'string') return body.detail
    if (Array.isArray(body?.detail)) return JSON.stringify(body.detail)
  } catch {
    // ignore JSON parse failure
  }
  return res.statusText || `Request failed with status ${res.status}`
}

async function requestJson<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers)
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetchWithTimeout(`${getApiBaseUrl()}${path}`, {
    ...options,
    headers,
  })
  if (!res.ok) {
    const detail = await parseErrorDetail(res)
    throw new ApiError(res.status, detail)
  }
  return (await res.json()) as T
}

export async function checkHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health', { method: 'GET' })
}

export async function login(payload: LoginRequest): Promise<TokenResponse> {
  return requestJson<TokenResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function getAnalyzePresets(
  token: string,
): Promise<Record<string, DemoPresetEntry>> {
  return requestJson<Record<string, DemoPresetEntry>>(
    '/analyze/presets',
    { method: 'GET' },
    token,
  )
}

export async function analyzeMandate(
  token: string,
  payload: BackendAnalyzeRequest,
): Promise<BackendAnalyzeResponse> {
  return requestJson<BackendAnalyzeResponse>(
    '/analyze',
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
    token,
  )
}

export async function requestApprovalToken(
  token: string,
  analysisId: string,
): Promise<ApprovalTokenResponse> {
  return requestJson<ApprovalTokenResponse>(
    `/escalations/request-approval/${encodeURIComponent(analysisId)}`,
    { method: 'POST' },
    token,
  )
}

export async function createEscalation(
  token: string,
  payload: EscalateRequest,
): Promise<EscalationResponse> {
  return requestJson<EscalationResponse>(
    '/escalations',
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
    token,
  )
}
