import { Link, useParams, useSearchParams } from 'react-router-dom'

type ResultType = 'success' | 'failed' | 'pos_pending' | 'already_done' | 'unknown'

function getResultType(params: URLSearchParams): ResultType {
  const payment = params.get('payment')
  const status = params.get('status')

  if (payment === 'done' || status === 'success') return 'success'
  if (payment === 'failed' || status === 'failed') return 'failed'
  if (status === 'pos_pending') return 'pos_pending'
  if (status === 'already_processed') return 'already_done'
  return 'unknown'
}

const RESULT_CONFIG: Record<ResultType, { icon: string; title: string; message: string }> = {
  success: {
    icon: '✅',
    title: 'Odeme Basarili!',
    message: 'Odemeniz alindi. Afiyet olsun!',
  },
  failed: {
    icon: '❌',
    title: 'Odeme Basarisiz',
    message: 'Bir sorun olustu. Lutfen tekrar deneyin.',
  },
  pos_pending: {
    icon: '📋',
    title: 'POS Talebi Iletildi',
    message: 'Personel POS ile masaniza gelecektir. Lutfen bekleyiniz.',
  },
  already_done: {
    icon: '✅',
    title: 'Odeme Zaten Yapildi',
    message: 'Bu odeme daha once gerceklestirildi.',
  },
  unknown: {
    icon: '⏳',
    title: 'Odeme Durumu',
    message: 'Odeme durumunuz kontrol ediliyor.',
  },
}

export default function PaymentResult() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const [params] = useSearchParams()
  const result = getResultType(params)
  const config = RESULT_CONFIG[result]

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-8 text-center gap-6">
      <div className="text-6xl">{config.icon}</div>
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{config.title}</h1>
        <p className="text-gray-500 mt-2">{config.message}</p>
      </div>
      <Link
        to={`/session/${sessionId}/check`}
        className="px-8 py-3 bg-brand-600 text-white font-bold rounded-2xl"
      >
        Adisyona Don
      </Link>
    </div>
  )
}
