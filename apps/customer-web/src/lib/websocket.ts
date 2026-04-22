export type WebSocketEventType =
  | 'session.updated' | 'order.submitted' | 'check.updated'
  | 'claim.reserved' | 'claim.released'
  | 'payment.pending' | 'payment.succeeded' | 'payment.failed'
  | 'session.closed'

export interface WebSocketEvent {
  type: WebSocketEventType
  session_id: string
  payload: Record<string, unknown>
}

type EventHandler = (event: WebSocketEvent) => void

export function createSessionSocket(sessionId: string, onEvent: EventHandler): () => void {
  const WS_BASE = import.meta.env.VITE_WS_URL ?? `ws://${window.location.host}`
  let ws: WebSocket | null = null
  let retryDelay = 1000
  let stopped = false

  function connect() {
    ws = new WebSocket(`${WS_BASE}/ws/session/${sessionId}`)

    ws.onmessage = (msg) => {
      try {
        const event = JSON.parse(msg.data) as WebSocketEvent
        onEvent(event)
      } catch {
        // ignore malformed messages
      }
    }

    ws.onclose = () => {
      if (!stopped) {
        setTimeout(() => {
          retryDelay = Math.min(retryDelay * 2, 30_000)
          connect()
        }, retryDelay)
      }
    }

    ws.onopen = () => {
      retryDelay = 1000
    }
  }

  connect()

  return () => {
    stopped = true
    ws?.close()
  }
}
