import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import clsx from 'clsx'
import { api } from '../lib/api'
import { useSessionStore } from '../store/session'
import { useMenuCartStore } from '../store/menuCart'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorState from '../components/ErrorState'
import OrderConfirmSheet from '../components/OrderConfirmSheet'

const fmt = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(n)

export default function MenuPage() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const navigate = useNavigate()
  const { venueName, tableName, customerToken } = useSessionStore()
  const { items, addItem, removeItem, clear, totalQuantity, totalAmount } = useMenuCartStore()
  const [activeCategory, setActiveCategory] = useState(0)
  const [showSheet, setShowSheet] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['menu', sessionId],
    queryFn: () => api.getMenu(sessionId!),
    enabled: !!sessionId,
  })

  if (isLoading) return <LoadingSpinner message="Menü yükleniyor..." />
  if (error) return <ErrorState message="Menü yüklenemedi" onRetry={refetch} />

  const categories = data?.categories ?? []
  const activeItems = categories[activeCategory]?.items.filter((i) => i.active) ?? []

  function getQuantity(menuItemId: string) {
    return items.find((i) => i.menuItemId === menuItemId)?.quantity ?? 0
  }

  async function handleSubmitOrder() {
    if (!sessionId || !customerToken || items.length === 0) return
    setSubmitting(true)
    try {
      await api.createOrder(
        sessionId,
        customerToken,
        items.map((i) => ({ menu_item_id: i.menuItemId, quantity: i.quantity })),
      )
      clear()
      setShowSheet(false)
      navigate(`/session/${sessionId}/check`)
    } catch (err: any) {
      alert(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const cartTotal = totalAmount()
  const cartCount = totalQuantity()

  return (
    <div className="min-h-screen bg-gray-50 pb-28">
      <header className="bg-white border-b sticky top-0 z-10">
        <div className="px-4 py-3 flex items-center justify-between">
          <div>
            <div className="font-bold text-gray-900">{venueName ?? 'Menü'}</div>
            <div className="text-xs text-gray-500">{tableName}</div>
          </div>
          <button
            onClick={() => navigate(`/session/${sessionId}/check`)}
            className="text-sm text-brand-600 font-medium"
          >
            Adisyon →
          </button>
        </div>
        <div className="flex gap-2 px-4 pb-3 overflow-x-auto scrollbar-hide">
          {categories.map((cat, i) => (
            <button
              key={cat.id}
              onClick={() => setActiveCategory(i)}
              className={clsx(
                'flex-shrink-0 px-4 py-1.5 rounded-full text-sm font-medium transition-colors',
                activeCategory === i ? 'bg-brand-600 text-white' : 'bg-gray-100 text-gray-600',
              )}
            >
              {cat.name}
            </button>
          ))}
        </div>
      </header>

      <div className="p-4 space-y-3">
        {activeItems.map((item) => {
          const qty = getQuantity(item.id)
          return (
            <div key={item.id} className="bg-white rounded-xl p-4 border border-gray-100">
              <div className="flex justify-between items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-gray-900">{item.name}</div>
                  {item.description && (
                    <div className="text-sm text-gray-500 mt-0.5 line-clamp-2">{item.description}</div>
                  )}
                  <div className="font-bold text-gray-900 mt-1">{fmt(item.price)}</div>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  {qty > 0 ? (
                    <>
                      <button
                        onClick={() => removeItem(item.id)}
                        className="w-8 h-8 rounded-full bg-gray-100 text-gray-700 font-bold text-lg flex items-center justify-center active:scale-90 transition-transform"
                      >
                        −
                      </button>
                      <span className="w-5 text-center font-bold text-gray-900">{qty}</span>
                    </>
                  ) : null}
                  <button
                    onClick={() => addItem({ menuItemId: item.id, name: item.name, price: item.price })}
                    className="w-8 h-8 rounded-full bg-brand-600 text-white font-bold text-lg flex items-center justify-center active:scale-90 transition-transform"
                  >
                    +
                  </button>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {cartCount > 0 && (
        <div className="fixed bottom-0 left-0 right-0 p-4 bg-white border-t safe-area-inset-bottom">
          <button
            onClick={() => setShowSheet(true)}
            className="w-full py-4 bg-brand-600 text-white font-bold text-base rounded-2xl flex items-center justify-between px-5 active:scale-[0.98] transition-transform"
          >
            <span className="bg-white/20 rounded-lg px-2 py-0.5 text-sm font-bold">
              {cartCount} ürün
            </span>
            <span>Siparişi Onayla</span>
            <span className="font-bold">{fmt(cartTotal)}</span>
          </button>
        </div>
      )}

      {showSheet && (
        <OrderConfirmSheet
          items={items}
          totalAmount={cartTotal}
          submitting={submitting}
          onConfirm={handleSubmitOrder}
          onClose={() => setShowSheet(false)}
        />
      )}
    </div>
  )
}
