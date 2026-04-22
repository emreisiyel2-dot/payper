export interface Venue { id: string; name: string; slug: string; currency: string; timezone: string }
export interface Table { id: string; venue_id: string; name: string; qr_token: string; active: boolean }
export interface TableSession { id: string; venue_id: string; table_id: string; status: 'open' | 'closing' | 'closed'; opened_at: string }
export interface CustomerSession { id: string; table_session_id: string; anonymous_token: string; display_name?: string }
export interface MenuCategory { id: string; name: string; sort_order: number; items: MenuItem[] }
export interface MenuItem { id: string; name: string; description?: string; price: number; currency: string; active: boolean }
export interface Check { id: string; table_session_id: string; subtotal_amount: number; total_amount: number; remaining_amount: number; status: string; line_items: CheckLineItem[] }
export interface CheckLineItem { id: string; name: string; unit_price: number; quantity_total: number; quantity_unclaimed: number; quantity_paid: number; status: 'open' | 'reserved' | 'partially_paid' | 'paid' | 'cancelled' }
export interface SplitClaim { id: string; claim_type: 'item' | 'equal_split' | 'custom_amount' | 'remaining_balance'; amount: number; status: string; reservation_expires_at: string }
export interface PaymentIntent { id: string; amount: number; currency: string; status: string; payment_url?: string }
export type WebSocketEventType = 'session.updated' | 'order.submitted' | 'check.updated' | 'claim.reserved' | 'claim.released' | 'payment.pending' | 'payment.succeeded' | 'payment.failed' | 'session.closed'
export interface WebSocketEvent { type: WebSocketEventType; session_id: string; payload: Record<string, unknown> }
