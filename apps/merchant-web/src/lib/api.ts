import { getToken } from './auth'

const BASE = '/api/v1'

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken()
  const res = await fetch(`${BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }))
    throw new Error(err.error ?? `HTTP ${res.status}`)
  }
  return res.json()
}

export interface PosRequest {
  id: string
  amount: number
  status: string
  session_id: string
  created_at: string
}

export interface PaymentAccount {
  id: string
  venue_id: string
  provider_name: string
  display_name: string
  is_active: boolean
  environment: string
}

export const merchantApi = {
  login: (email: string, password: string) =>
    apiFetch<{ access_token: string; merchant: { id: string; email: string; name: string }; venue_ids: string[] }>(
      '/admin/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }
    ),
  getDashboard: (venueId: string) =>
    apiFetch<{ venue_id: string; active_sessions: number; sessions: any[] }>(`/admin/venues/${venueId}/dashboard`),
  getSession: (sessionId: string) =>
    apiFetch<any>(`/admin/table-sessions/${sessionId}`),
  refreshFromPos: (sessionId: string, provider = 'mock') =>
    apiFetch<any>(`/internal/pos/${provider}/sync/check/${sessionId}`, { method: 'POST' }),

  // POS requests
  listPosRequests: (venueId: string) =>
    apiFetch<PosRequest[]>(`/merchant/venues/${venueId}/pos-requests`),
  confirmPos: (venueId: string, intentId: string) =>
    apiFetch<{ id: string; amount: number; status: string; message: string }>(
      `/merchant/venues/${venueId}/payment-intents/${intentId}/confirm-pos`,
      { method: 'POST' },
    ),
  cancelPos: (venueId: string, intentId: string) =>
    apiFetch<{ id: string; amount: number; status: string; message: string }>(
      `/merchant/venues/${venueId}/payment-intents/${intentId}/cancel-pos`,
      { method: 'POST' },
    ),

  // Payment account
  getPaymentAccount: (venueId: string) =>
    apiFetch<PaymentAccount>(`/merchant/venues/${venueId}/payment-account`),
  createPaymentAccount: (venueId: string, data: { provider_name: string; display_name: string; credentials: Record<string, string> }) =>
    apiFetch<PaymentAccount>(
      `/merchant/venues/${venueId}/payment-account`,
      { method: 'POST', body: JSON.stringify(data) },
    ),
}
