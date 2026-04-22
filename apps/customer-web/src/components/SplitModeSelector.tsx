import clsx from 'clsx'
import type { SplitMode } from '../store/cart'

interface SplitModeSelectorProps {
  mode: SplitMode
  onChange: (mode: SplitMode) => void
}

const MODES: { id: SplitMode; label: string; icon: string }[] = [
  { id: 'items', label: 'Kalem Seç', icon: '☑️' },
  { id: 'equal', label: 'Eşit Böl', icon: '➗' },
  { id: 'custom', label: 'Tutar Gir', icon: '✏️' },
  { id: 'remaining', label: 'Kalanı Öde', icon: '💳' },
]

export default function SplitModeSelector({ mode, onChange }: SplitModeSelectorProps) {
  return (
    <div className="grid grid-cols-2 gap-2">
      {MODES.map((m) => (
        <button
          key={m.id}
          onClick={() => onChange(m.id)}
          className={clsx(
            'flex flex-col items-center gap-1 p-3 rounded-xl border-2 font-medium text-sm transition-all',
            mode === m.id
              ? 'border-brand-500 bg-brand-50 text-brand-700'
              : 'border-gray-200 bg-white text-gray-600 active:bg-gray-50',
          )}
        >
          <span className="text-xl">{m.icon}</span>
          <span>{m.label}</span>
        </button>
      ))}
    </div>
  )
}
