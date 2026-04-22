const API_BASE = import.meta.env.VITE_API_URL ?? ''

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}/api/v1${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }))
    throw new Error(err.error ?? `HTTP ${res.status}`)
  }
  return res.json()
}

export interface QRScanResponse {
  table_session: { id: string; venue_id: string; table_id: string; status: string; opened_at: string }
  customer_session: { id: string; table_session_id: string; anonymous_token: string }
  venue_name: string
  table_name: string
}

export interface MenuCategory {
  id: string; name: string; sort_order: number
  items: { id: string; name: string; description?: string; price: number; currency: string; active: boolean }[]
}

export interface CheckLineItem {
  id: string; name: string; unit_price: number
  quantity_total: number; quantity_unclaimed: number; quantity_paid: number; status: string
  is_shared: boolean
  amount_reserved: number
  amount_paid: number
  remaining_allocatable: number
}

export interface Check {
  id: string; table_session_id: string
  subtotal_amount: number; total_amount: number; remaining_amount: number; status: string
  line_items: CheckLineItem[]
}

export interface SplitClaim {
  id: string; claim_type: string; amount: number; status: string; reservation_expires_at: string
}

export interface ClaimsResponse { claims: SplitClaim[]; total_amount: number }

export interface PaymentIntent {
  id: string; amount: number; currency: string; status: string; payment_url?: string
}

export const api = {
  scanQR: (venueSlug: string, qrToken: string) =>
    apiFetch<QRScanResponse>(`/public/venues/${venueSlug}/tables/${qrToken}`),

  getMenu: (sessionId: string) =>
    apiFetch<{ venue_id: string; categories: MenuCategory[] }>(`/public/sessions/${sessionId}/menu`),

  getCheck: async (sessionId: string): Promise<Check | null> => {
    const res = await fetch(`${API_BASE}/api/v1/public/sessions/${sessionId}/check`, {
      headers: { 'Content-Type': 'application/json' },
    })
    if (res.status === 404) return null
    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: res.statusText }))
      throw new Error(err.error ?? `HTTP ${res.status}`)
    }
    return res.json()
  },

  reserveItems: (sessionId: string, customerToken: string, items: { check_line_item_id: string; quantity: number; split_denominator?: number }[]) =>
    apiFetch<ClaimsResponse>(`/public/sessions/${sessionId}/claims/reserve`, {
      method: 'POST',
      body: JSON.stringify({ customer_session_token: customerToken, items }),
    }),

  equalSplit: (sessionId: string, customerToken: string, participantCount: number) =>
    apiFetch<ClaimsResponse>(`/public/sessions/${sessionId}/claims/equal-split`, {
      method: 'POST',
      body: JSON.stringify({ customer_session_token: customerToken, participant_count: participantCount }),
    }),

  customAmount: (sessionId: string, customerToken: string, amount: number) =>
    apiFetch<ClaimsResponse>(`/public/sessions/${sessionId}/claims/custom-amount`, {
      method: 'POST',
      body: JSON.stringify({ customer_session_token: customerToken, amount }),
    }),

  payRemaining: (sessionId: string, customerToken: string) =>
    apiFetch<ClaimsResponse>(`/public/sessions/${sessionId}/claims/pay-remaining`, {
      method: 'POST',
      body: JSON.stringify({ customer_session_token: customerToken }),
    }),

  createPaymentIntent: (sessionId: string, customerToken: string, claimIds: string[], payMethod: 'online_card' | 'pos_terminal' = 'online_card') =>
    apiFetch<PaymentIntent>(`/public/sessions/${sessionId}/payments/intents`, {
      method: 'POST',
      body: JSON.stringify({
        customer_session_token: customerToken,
        claim_ids: claimIds,
        method: payMethod,
        return_url: `${window.location.origin}/session/${sessionId}/payment/result`,
      }),
    }),

  getPaymentIntent: (intentId: string) =>
    apiFetch<PaymentIntent>(`/public/payments/intents/${intentId}`),

  createOrder: (sessionId: string, customerToken: string, items: { menu_item_id: string; quantity: number; notes?: string }[]) =>
    apiFetch<{ id: string; status: string; subtotal_amount: number }>(`/public/sessions/${sessionId}/orders`, {
      method: 'POST',
      body: JSON.stringify({ customer_session_token: customerToken, items }),
    }),
}
