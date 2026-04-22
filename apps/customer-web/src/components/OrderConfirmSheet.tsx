import type { MenuCartItem } from '../store/menuCart'

const fmt = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(n)

interface Props {
  items: MenuCartItem[]
  totalAmount: number
  submitting: boolean
  onConfirm: () => void
  onClose: () => void
}

export default function OrderConfirmSheet({ items, totalAmount, submitting, onConfirm, onClose }: Props) {
  return (
    <>
      <div className="fixed inset-0 bg-black/40 z-40" onClick={onClose} />
      <div className="fixed bottom-0 left-0 right-0 z-50 bg-white rounded-t-2xl shadow-xl">
        <div className="w-10 h-1 bg-gray-200 rounded-full mx-auto mt-3 mb-4" />

        <div className="px-4 pb-4">
          <h2 className="font-bold text-gray-900 text-lg mb-3">Siparişini Onayla</h2>

          <div className="space-y-2 mb-4 max-h-60 overflow-y-auto">
            {items.map((item) => (
              <div key={item.menuItemId} className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0">
                <div className="flex items-center gap-2">
                  <span className="w-6 h-6 rounded-full bg-brand-100 text-brand-700 text-xs font-bold flex items-center justify-center flex-shrink-0">
                    {item.quantity}
                  </span>
                  <span className="text-sm font-medium text-gray-900">{item.name}</span>
                </div>
                <span className="text-sm font-semibold text-gray-900">
                  {fmt(item.price * item.quantity)}
                </span>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-between py-3 border-t border-gray-100 mb-4">
            <span className="font-semibold text-gray-700">Toplam</span>
            <span className="font-bold text-lg text-gray-900">{fmt(totalAmount)}</span>
          </div>

          <button
            onClick={onConfirm}
            disabled={submitting}
            className="w-full py-4 bg-brand-600 disabled:bg-gray-200 disabled:text-gray-400 text-white font-bold text-lg rounded-2xl"
          >
            {submitting ? 'Sipariş veriliyor...' : 'Sipariş Ver'}
          </button>
        </div>
      </div>
    </>
  )
}
