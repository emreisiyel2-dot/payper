import clsx from 'clsx'

interface AmountDisplayProps {
  amount: number
  label?: string
  size?: 'sm' | 'md' | 'lg'
  highlight?: boolean
}

export default function AmountDisplay({ amount, label, size = 'md', highlight = false }: AmountDisplayProps) {
  const formatted = new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(amount)
  return (
    <div className="flex flex-col items-center">
      {label && <span className="text-xs text-gray-500 uppercase tracking-wide mb-1">{label}</span>}
      <span className={clsx(
        'font-bold tabular-nums',
        size === 'sm' && 'text-base',
        size === 'md' && 'text-2xl',
        size === 'lg' && 'text-4xl',
        highlight ? 'text-brand-600' : 'text-gray-900',
      )}>
        {formatted}
      </span>
    </div>
  )
}
