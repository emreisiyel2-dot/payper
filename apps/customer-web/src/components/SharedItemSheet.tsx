import { useState } from 'react'
import clsx from 'clsx'
import type { SharedSelection } from '../store/cart'

interface Props {
  itemName: string
  unitPrice: number
  remainingAllocatable: number
  currentSelection: SharedSelection | undefined
  onConfirm: (sel: SharedSelection) => void
  onRemove: () => void
  onClose: () => void
}

const fmt = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(n)

export default function SharedItemSheet({
  itemName, unitPrice, remainingAllocatable,
  currentSelection, onConfirm, onRemove, onClose,
}: Props) {
  const [mode, setMode] = useState<'full' | 'split'>(currentSelection?.mode ?? 'full')
  const [splitCount, setSplitCount] = useState(currentSelection?.splitCount ?? 2)

  const previewAmount = mode === 'full' ? unitPrice : unitPrice / splitCount
  const alreadyAllocated = unitPrice - remainingAllocatable
  const allocationPercent = Math.min(100, Math.round((alreadyAllocated / unitPrice) * 100))
  const isFullyAllocated = remainingAllocatable <= 0

  function handleConfirm() {
    onConfirm({ mode, splitCount: mode === 'full' ? 1 : splitCount })
  }

  return (
    <>
      <div className="fixed inset-0 bg-black/40 z-40" onClick={onClose} />
      <div className="fixed bottom-0 left-0 right-0 z-50 bg-white rounded-t-2xl shadow-xl">
        <div className="w-10 h-1 bg-gray-200 rounded-full mx-auto mt-3 mb-4" />

        <div className="px-4 pb-2">
          <div className="flex items-center justify-between mb-1">
            <span className="font-bold text-gray-900">{itemName}</span>
            <span className="text-sm text-gray-500">{fmt(unitPrice)}</span>
          </div>
          <p className="text-xs text-gray-400 mb-3">Bu ortak ürünü nasıl ödemek istersiniz?</p>

          {alreadyAllocated > 0 && (
            <div className="mb-4">
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>Rezerve edildi</span>
                <span>{fmt(alreadyAllocated)} / {fmt(unitPrice)}</span>
              </div>
              <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-purple-400 rounded-full transition-all"
                  style={{ width: `${allocationPercent}%` }}
                />
              </div>
              {isFullyAllocated && (
                <p className="text-xs text-red-500 mt-1">Bu ürün tamamen rezerve edilmiş.</p>
              )}
            </div>
          )}

          <div className="space-y-2 mb-4">
            <button
              onClick={() => setMode('full')}
              disabled={isFullyAllocated}
              className={clsx(
                'w-full flex items-center gap-3 p-3 rounded-xl border-2 text-left transition-all',
                mode === 'full' ? 'border-brand-500 bg-brand-50' : 'border-gray-100',
                isFullyAllocated && 'opacity-40 cursor-not-allowed',
              )}
            >
              <div className={clsx('w-5 h-5 rounded-full border-2 flex-shrink-0 flex items-center justify-center',
                mode === 'full' ? 'border-brand-500' : 'border-gray-300')}>
                {mode === 'full' && <div className="w-2.5 h-2.5 rounded-full bg-brand-500" />}
              </div>
              <div>
                <div className="font-medium text-gray-900 text-sm">Sadece bana yaz</div>
                <div className="text-xs text-gray-500">{fmt(unitPrice)} ödüyorsun</div>
              </div>
            </button>

            <button
              onClick={() => setMode('split')}
              disabled={isFullyAllocated}
              className={clsx(
                'w-full flex items-center gap-3 p-3 rounded-xl border-2 text-left transition-all',
                mode === 'split' ? 'border-brand-500 bg-brand-50' : 'border-gray-100',
                isFullyAllocated && 'opacity-40 cursor-not-allowed',
              )}
            >
              <div className={clsx('w-5 h-5 rounded-full border-2 flex-shrink-0 flex items-center justify-center',
                mode === 'split' ? 'border-brand-500' : 'border-gray-300')}>
                {mode === 'split' && <div className="w-2.5 h-2.5 rounded-full bg-brand-500" />}
              </div>
              <div className="flex-1">
                <div className="font-medium text-gray-900 text-sm">Kişilere böl</div>
                <div className="text-xs text-gray-500">
                  {mode === 'split' ? `${fmt(unitPrice / splitCount)} ödüyorsun` : 'Kişi sayısı seç'}
                </div>
              </div>
            </button>

            {mode === 'split' && (
              <div className="flex items-center justify-center gap-5 py-2">
                <button
                  onClick={() => setSplitCount((n) => Math.max(2, n - 1))}
                  className="w-9 h-9 rounded-full bg-gray-100 text-lg font-bold"
                >−</button>
                <span className="text-xl font-bold w-8 text-center">{splitCount}</span>
                <button
                  onClick={() => setSplitCount((n) => Math.min(20, n + 1))}
                  className="w-9 h-9 rounded-full bg-gray-100 text-lg font-bold"
                >+</button>
              </div>
            )}
          </div>

          {!isFullyAllocated && (
            <div className="text-center text-sm text-gray-500 mb-3">
              Payın: <span className="font-semibold text-gray-900">{fmt(previewAmount)}</span>
            </div>
          )}

          <button
            onClick={handleConfirm}
            disabled={isFullyAllocated}
            className="w-full py-3.5 bg-brand-600 disabled:bg-gray-200 disabled:text-gray-400 text-white font-bold rounded-xl mb-2"
          >
            Ekle
          </button>

          {currentSelection && (
            <button
              onClick={onRemove}
              className="w-full py-3 text-sm text-red-500 font-medium"
            >
              Seçimi kaldır
            </button>
          )}
        </div>
        <div className="h-safe-area-inset-bottom" />
      </div>
    </>
  )
}
