import { create } from 'zustand'
import { clearToken, saveToken } from '../lib/auth'

interface AuthState {
  token: string | null
  merchant: { id: string; email: string; name: string } | null
  venueId: string | null
  login: (token: string, merchant: any, venueIds?: string[]) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  token: localStorage.getItem('payper_merchant_token'),
  merchant: null,
  venueId: localStorage.getItem('payper_venue_id'),
  login: (token, merchant, venueIds) => {
    saveToken(token)
    const venueId = venueIds?.[0] || null
    if (venueId) localStorage.setItem('payper_venue_id', venueId)
    set({ token, merchant, venueId })
  },
  logout: () => {
    clearToken()
    localStorage.removeItem('payper_venue_id')
    set({ token: null, merchant: null, venueId: null })
  },
}))
