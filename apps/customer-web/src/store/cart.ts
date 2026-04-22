import { create } from 'zustand'

export type SplitMode = 'items' | 'equal' | 'custom' | 'remaining'

export type SharedSelectionMode = 'full' | 'split'

export interface SharedSelection {
  mode: SharedSelectionMode
  splitCount: number
}

interface CartState {
  selectedVirtualKeys: string[]
  sharedSelections: Record<string, SharedSelection>
  splitMode: SplitMode
  customAmount: string
  participantCount: number
  pendingClaimIds: string[]
  pendingClaimsTotal: number
  toggleItem: (virtualKey: string) => void
  setSharedSelection: (virtualKey: string, sel: SharedSelection) => void
  clearSharedSelection: (virtualKey: string) => void
  setSplitMode: (mode: SplitMode) => void
  setCustomAmount: (amount: string) => void
  setParticipantCount: (n: number) => void
  setPendingClaims: (ids: string[], total: number) => void
  clearCart: () => void
}

export const useCartStore = create<CartState>((set) => ({
  selectedVirtualKeys: [],
  sharedSelections: {},
  splitMode: 'items',
  customAmount: '',
  participantCount: 2,
  pendingClaimIds: [],
  pendingClaimsTotal: 0,
  toggleItem: (virtualKey) =>
    set((s) => ({
      selectedVirtualKeys: s.selectedVirtualKeys.includes(virtualKey)
        ? s.selectedVirtualKeys.filter((k) => k !== virtualKey)
        : [...s.selectedVirtualKeys, virtualKey],
    })),
  setSharedSelection: (virtualKey, sel) =>
    set((s) => ({
      sharedSelections: { ...s.sharedSelections, [virtualKey]: sel },
      selectedVirtualKeys: s.selectedVirtualKeys.includes(virtualKey)
        ? s.selectedVirtualKeys
        : [...s.selectedVirtualKeys, virtualKey],
    })),
  clearSharedSelection: (virtualKey) =>
    set((s) => {
      const { [virtualKey]: _, ...rest } = s.sharedSelections
      return {
        sharedSelections: rest,
        selectedVirtualKeys: s.selectedVirtualKeys.filter((k) => k !== virtualKey),
      }
    }),
  setSplitMode: (splitMode) => set({ splitMode, selectedVirtualKeys: [], sharedSelections: {} }),
  setCustomAmount: (customAmount) => set({ customAmount }),
  setParticipantCount: (participantCount) => set({ participantCount }),
  setPendingClaims: (pendingClaimIds, pendingClaimsTotal) => set({ pendingClaimIds, pendingClaimsTotal }),
  clearCart: () => set({ selectedVirtualKeys: [], sharedSelections: {}, pendingClaimIds: [], pendingClaimsTotal: 0, customAmount: '' }),
}))
