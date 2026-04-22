import { useEffect, useState } from 'react'
import { useNavigate, useParams, Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import { createSessionSocket } from '../lib/websocket'
import { useSessionStore } from '../store/session'
import { useCartStore } from '../store/cart'
import LineItem from '../components/LineItem'
import SharedItemSheet from '../components/SharedItemSheet'
import SplitModeSelector from '../components/SplitModeSelector'
import AmountDisplay from '../components/AmountDisplay'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorState from '../components/ErrorState'

export default function CheckPage() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const navigate = useNavigate()
  const { customerToken, venueName, tableName } = useSessionStore()
  const {
    selectedVirtualKeys, sharedSelections,
    splitMode, customAmount, participantCount,
    toggleItem, setSharedSelection, clearSharedSelection,
    setSplitMode, setParticipantCount, setCustomAmount, setPendingClaims,
  } = useCartStore()
  const queryClient = useQueryClient()

  const [sheetItem, setSheetItem] = useState<{ virtualKey: string; name: string; unitPrice: number; remainingAllocatable: number } | null>(null)

  const { data: check, isLoading, error, refetch } = useQuery({
    queryKey: ['check', sessionId],
    queryFn: () => api.getCheck(sessionId!),
    enabled: !!sessionId,
  })

  useEffect(() => {
    if (!sessionId) return
    return createSessionSocket(sessionId, (event) => {
      if (event.type === 'check.updated' || event.type === 'payment.succeeded') {
        queryClient.invalidateQueries({ queryKey: ['check', sessionId] })
      }
    })
  }, [sessionId, queryClient])

  if (isLoading) return <LoadingSpinner message="Adisyon yükleniyor..." />
  if (error) return <ErrorState message="Adisyon yüklenemedi" onRetry={refetch} />
  if (!check) return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-8 text-center gap-6">
      <div className="text-5xl">🍽️</div>
      <div>
        <h1 className="text-xl font-bold text-gray-900">Adisyon henüz boş</h1>
        <p className="text-gray-500 mt-2 text-sm">Menüden sipariş verin, burada görünür.</p>
      </div>
      <Link to={`/session/${sessionId}/menu`} className="px-8 py-3 bg-brand-600 text-white font-bold rounded-2xl">
        Menüye Git
      </Link>
    </div>
  )

  const expandedItems = check.line_items.flatMap((item) =>
    Array.from({ length: item.quantity_total }, (_, i) => ({
      ...item,
      status: i < item.quantity_paid ? 'paid' : item.status === 'partially_paid' ? 'open' : item.status,
      virtualKey: `${item.id}:${i}`,
    }))
  )

  function handleItemToggle(virtualKey: string) {
    const expanded = expandedItems.find((e) => e.virtualKey === virtualKey)
    if (!expanded) return

    if (expanded.is_shared) {
      setSheetItem({ virtualKey, name: expanded.name, unitPrice: expanded.unit_price, remainingAllocatable: expanded.remaining_allocatable })
    } else {
      toggleItem(virtualKey)
    }
  }

  async function handlePay() {
    if (!sessionId || !customerToken) return
    try {
      let result
      if (splitMode === 'items') {
        const grouped: Record<string, { quantity: number; split_denominator: number }> = {}
        for (const key of selectedVirtualKeys) {
          const id = key.split(':')[0]
          const sel = sharedSelections[key]
          if (!grouped[id]) grouped[id] = { quantity: 0, split_denominator: sel?.splitCount ?? 1 }
          grouped[id].quantity += 1
        }
        result = await api.reserveItems(sessionId, customerToken,
          Object.entries(grouped).map(([id, { quantity, split_denominator }]) => ({
            check_line_item_id: id,
            quantity,
            split_denominator,
          }))
        )
      } else if (splitMode === 'equal') {
        result = await api.equalSplit(sessionId, customerToken, participantCount)
      } else if (splitMode === 'custom') {
        result = await api.customAmount(sessionId, customerToken, parseFloat(customAmount))
      } else {
        result = await api.payRemaining(sessionId, customerToken)
      }
      setPendingClaims(result.claims.map((c) => c.id), result.total_amount)
      navigate(`/session/${sessionId}/payment`)
    } catch (err: any) {
      alert(err.message)
    }
  }

  const canPay = splitMode === 'items' ? selectedVirtualKeys.length > 0
    : splitMode === 'custom' ? parseFloat(customAmount) > 0
    : true

  return (
    <div className="min-h-screen bg-gray-50 pb-36">
      <header className="bg-white border-b sticky top-0 z-10 px-4 py-3">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-bold text-gray-900">{venueName ?? 'Adisyon'}</div>
            <div className="text-xs text-gray-500">{tableName}</div>
          </div>
          <Link to={`/session/${sessionId}/menu`} className="text-sm text-brand-600 font-medium">Menü</Link>
        </div>
      </header>

      <div className="p-4 space-y-4">
        <div className="bg-white rounded-2xl p-4 border border-gray-100 flex justify-around">
          <AmountDisplay amount={check.total_amount} label="Toplam" size="sm" />
          <div className="w-px bg-gray-100" />
          <AmountDisplay amount={check.remaining_amount} label="Kalan" size="md" highlight />
        </div>

        <div className="space-y-2">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide px-1">Kalemler</h2>
          {expandedItems.map((item) => (
            <LineItem
              key={item.virtualKey}
              item={item}
              virtualKey={item.virtualKey}
              selected={selectedVirtualKeys.includes(item.virtualKey)}
              selectable={splitMode === 'items'}
              sharedSelection={sharedSelections[item.virtualKey]}
              onToggle={handleItemToggle}
            />
          ))}
        </div>

        <div className="space-y-3">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide px-1">Ödeme Yöntemi</h2>
          <SplitModeSelector mode={splitMode} onChange={setSplitMode} />

          {splitMode === 'equal' && (
            <div className="bg-white rounded-xl p-4 border border-gray-100">
              <label className="text-sm font-medium text-gray-700">Kaç kişiyle bölüşüyorsunuz?</label>
              <div className="flex items-center gap-4 mt-2">
                <button onClick={() => setParticipantCount(Math.max(2, participantCount - 1))} className="w-10 h-10 rounded-full bg-gray-100 text-xl font-bold">−</button>
                <span className="text-2xl font-bold w-8 text-center">{participantCount}</span>
                <button onClick={() => setParticipantCount(participantCount + 1)} className="w-10 h-10 rounded-full bg-gray-100 text-xl font-bold">+</button>
              </div>
              <div className="mt-2 text-sm text-gray-500">
                Payınız: {new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(check.remaining_amount / participantCount)}
              </div>
            </div>
          )}

          {splitMode === 'custom' && (
            <div className="bg-white rounded-xl p-4 border border-gray-100">
              <label className="text-sm font-medium text-gray-700">Ödemek istediğiniz tutar (₺)</label>
              <input
                type="number"
                value={customAmount}
                onChange={(e) => setCustomAmount(e.target.value)}
                placeholder="0.00"
                className="mt-2 w-full text-2xl font-bold border-b-2 border-brand-500 outline-none pb-1 bg-transparent"
              />
            </div>
          )}
        </div>
      </div>

      <div className="fixed bottom-0 left-0 right-0 bg-white border-t p-4 safe-area-inset-bottom">
        <button
          onClick={handlePay}
          disabled={!canPay}
          className="w-full py-4 bg-brand-600 disabled:bg-gray-200 disabled:text-gray-400 text-white font-bold text-lg rounded-2xl transition-colors"
        >
          Ödemeye Geç
        </button>
      </div>

      {sheetItem && (
        <SharedItemSheet
          itemName={sheetItem.name}
          unitPrice={sheetItem.unitPrice}
          remainingAllocatable={sheetItem.remainingAllocatable}
          currentSelection={sharedSelections[sheetItem.virtualKey]}
          onConfirm={(sel) => {
            setSharedSelection(sheetItem.virtualKey, sel)
            setSheetItem(null)
          }}
          onRemove={() => {
            clearSharedSelection(sheetItem.virtualKey)
            setSheetItem(null)
          }}
          onClose={() => setSheetItem(null)}
        />
      )}
    </div>
  )
}
