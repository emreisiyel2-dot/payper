import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface SessionState {
  sessionId: string | null
  customerToken: string | null
  venueName: string | null
  tableName: string | null
  setSession: (sessionId: string, customerToken: string, venueName: string, tableName: string) => void
  clearSession: () => void
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      sessionId: null,
      customerToken: null,
      venueName: null,
      tableName: null,
      setSession: (sessionId, customerToken, venueName, tableName) =>
        set({ sessionId, customerToken, venueName, tableName }),
      clearSession: () => set({ sessionId: null, customerToken: null, venueName: null, tableName: null }),
    }),
    { name: 'payper-session' },
  ),
)
