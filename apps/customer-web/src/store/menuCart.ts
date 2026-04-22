import { create } from 'zustand'

export interface MenuCartItem {
  menuItemId: string
  name: string
  price: number
  quantity: number
}

interface MenuCartState {
  items: MenuCartItem[]
  addItem: (item: Omit<MenuCartItem, 'quantity'>) => void
  removeItem: (menuItemId: string) => void
  setQuantity: (menuItemId: string, quantity: number) => void
  clear: () => void
  totalQuantity: () => number
  totalAmount: () => number
}

export const useMenuCartStore = create<MenuCartState>((set, get) => ({
  items: [],

  addItem: (newItem) =>
    set((s) => {
      const existing = s.items.find((i) => i.menuItemId === newItem.menuItemId)
      if (existing) {
        return { items: s.items.map((i) => i.menuItemId === newItem.menuItemId ? { ...i, quantity: i.quantity + 1 } : i) }
      }
      return { items: [...s.items, { ...newItem, quantity: 1 }] }
    }),

  removeItem: (menuItemId) =>
    set((s) => {
      const existing = s.items.find((i) => i.menuItemId === menuItemId)
      if (!existing) return s
      if (existing.quantity <= 1) return { items: s.items.filter((i) => i.menuItemId !== menuItemId) }
      return { items: s.items.map((i) => i.menuItemId === menuItemId ? { ...i, quantity: i.quantity - 1 } : i) }
    }),

  setQuantity: (menuItemId, quantity) =>
    set((s) => {
      if (quantity <= 0) return { items: s.items.filter((i) => i.menuItemId !== menuItemId) }
      const existing = s.items.find((i) => i.menuItemId === menuItemId)
      if (!existing) return s
      return { items: s.items.map((i) => i.menuItemId === menuItemId ? { ...i, quantity } : i) }
    }),

  clear: () => set({ items: [] }),

  totalQuantity: () => get().items.reduce((sum, i) => sum + i.quantity, 0),

  totalAmount: () => get().items.reduce((sum, i) => sum + i.price * i.quantity, 0),
}))
