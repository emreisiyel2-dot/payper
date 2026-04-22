import clsx from 'clsx'
import type { CheckLineItem } from '../lib/api'
import type { SharedSelection } from '../store/cart'

interface LineItemProps {
  item: CheckLineItem
  virtualKey: string
  selected: boolean
  selectable: boolean
  sharedSelection?: SharedSelection
  onToggle: (virtualKey: string) => void
}

const STATUS_LABELS: Record<string, { label: string; color: string }> = {
  open: { label: 'Açık', color: 'bg-gray-100 text-gray-600' },
  reserved: { label: 'Rezerve', color: 'bg-yellow-100 text-yellow-700' },
  partially_paid: { label: 'Kısmen Ödendi', color: 'bg-blue-100 text-blue-700' },
  paid: { label: 'Ödendi', color: 'bg-green-100 text-green-700' },
  cancelled: { label: 'İptal', color: 'bg-red-100 text-red-600' },
}

const fmt = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(n)

export default function LineItem({ item, virtualKey, selected, selectable, sharedSelection, onToggle }: LineItemProps) {
  const isPaid = item.status === 'paid'
  const statusInfo = STATUS_LABELS[item.status] ?? STATUS_LABELS.open

  const displayAmount = sharedSelection
    ? item.unit_price / sharedSelection.splitCount
    : item.unit_price

  return (
    <button
      onClick={() => selectable && !isPaid && onToggle(virtualKey)}
      disabled={isPaid || !selectable}
      className={clsx(
        'w-full flex items-center gap-3 p-4 rounded-xl border-2 text-left transition-all',
        selected && 'border-brand-500 bg-brand-50',
        !selected && 'border-gray-100 bg-white',
        isPaid && 'opacity-50 cursor-default',
        !isPaid && selectable && 'active:scale-[0.98]',
      )}
    >
      {selectable && !isPaid && (
        <div className={clsx(
          'w-5 h-5 rounded-md border-2 flex-shrink-0 flex items-center justify-center',
          selected ? 'border-brand-500 bg-brand-500' : 'border-gray-300',
        )}>
          {selected && <svg className="w-3 h-3 text-white" fill="currentColor" viewBox="0 0 12 12"><path d="M10 3L5 8.5 2 5.5" stroke="white" strokeWidth="1.5" fill="none" strokeLinecap="round"/></svg>}
        </div>
      )}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="font-medium text-gray-900 truncate">{item.name}</span>
          {item.is_shared && (
            <span className="text-xs px-1.5 py-0.5 rounded-md bg-purple-100 text-purple-700 font-medium flex-shrink-0">
              Ortak
            </span>
          )}
        </div>
        {sharedSelection && sharedSelection.splitCount > 1 && (
          <div className="text-xs text-purple-600 mt-0.5">
            {fmt(item.unit_price)} ÷ {sharedSelection.splitCount} kişi
          </div>
        )}
      </div>
      <div className="flex flex-col items-end gap-1">
        <span className="font-semibold text-gray-900">{fmt(displayAmount)}</span>
        <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium', statusInfo.color)}>
          {statusInfo.label}
        </span>
      </div>
    </button>
  )
}
