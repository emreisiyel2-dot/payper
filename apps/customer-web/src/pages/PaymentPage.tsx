import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import { useSessionStore } from '../store/session'
import { useCartStore } from '../store/cart'
import LoadingSpinner from '../components/LoadingSpinner'

const fmt = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(n)

export default function PaymentPage() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const navigate = useNavigate()
  const { customerToken } = useSessionStore()
  const { pendingClaimIds, pendingClaimsTotal, clearCart } = useCartStore()
  const [loading, setLoading] = useState<'online_card' | 'pos_terminal' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [posRequested, setPosRequested] = useState(false)

  async function handleOnlinePayment() {
    if (!sessionId || !customerToken || pendingClaimIds.length === 0) return
    setLoading('online_card')
    setError(null)
    try {
      const intent = await api.createPaymentIntent(sessionId, customerToken, pendingClaimIds, 'online_card')
      if (intent.payment_url) {
        clearCart()
        window.location.href = intent.payment_url
      }
    } catch (err: any) {
      setError(err.message)
      setLoading(null)
    }
  }

  async function handlePosRequest() {
    if (!sessionId || !customerToken || pendingClaimIds.length === 0) return
    setLoading('pos_terminal')
    setError(null)
    try {
      await api.createPaymentIntent(sessionId, customerToken, pendingClaimIds, 'pos_terminal')
      clearCart()
      setPosRequested(true)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(null)
    }
  }

  if (loading === 'online_card') {
    return <LoadingSpinner message="Odeme sayfasina yonlendiriliyorsunuz..." />
  }

  if (posRequested) {
    return (
      <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-8 text-center gap-6">
        <div className="text-6xl">📋</div>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Talebiniz Iletildi</h1>
          <p className="text-gray-500 mt-2">
            Personel POS ile masaniza gelecektir.<br />
            Lutfen bekleyiniz.
          </p>
        </div>
        <button
          onClick={() => navigate(`/session/${sessionId}/check`)}
          className="px-8 py-3 bg-brand-600 text-white font-bold rounded-2xl"
        >
          Adisyona Don
        </button>
      </div>
    )
  }

  if (pendingClaimIds.length === 0) {
    navigate(`/session/${sessionId}/check`, { replace: true })
    return null
  }

  const isLoading = loading !== null

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <header className="bg-white border-b px-4 py-3">
        <button onClick={() => navigate(-1)} className="text-brand-600 font-medium">← Geri</button>
      </header>

      <div className="flex-1 flex flex-col items-center justify-center p-8 gap-6">
        <div className="text-center">
          <div className="text-5xl mb-3">💳</div>
          <h1 className="text-2xl font-bold text-gray-900">Odeme Ozeti</h1>
        </div>

        <div className="w-full max-w-sm bg-white rounded-2xl border border-gray-100 p-6 space-y-4">
          <div className="flex justify-between items-center text-sm text-gray-500">
            <span>Secilen kalemler</span>
            <span className="font-medium text-gray-700">{pendingClaimIds.length} adet</span>
          </div>
          <div className="border-t border-gray-100 pt-4 flex justify-between items-center">
            <span className="font-semibold text-gray-900">Odenecek Tutar</span>
            <span className="text-2xl font-bold text-brand-600">{fmt(pendingClaimsTotal)}</span>
          </div>
        </div>

        {error && <p className="text-red-500 text-sm text-center">{error}</p>}

        <div className="w-full max-w-sm space-y-3">
          <button
            onClick={handleOnlinePayment}
            disabled={isLoading}
            className="w-full py-4 bg-brand-600 text-white font-bold text-lg rounded-2xl active:scale-[0.98] transition-transform disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? 'Yukleniyor...' : 'Kart ile Ode'}
          </button>

          <button
            onClick={handlePosRequest}
            disabled={isLoading}
            className="w-full py-4 bg-white text-gray-900 font-bold text-lg rounded-2xl border-2 border-gray-200 active:scale-[0.98] transition-transform disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading === 'pos_terminal' ? 'Gonderiliyor...' : 'POS Cagir'}
          </button>
        </div>

        <button
          onClick={() => navigate(-1)}
          className="text-sm text-gray-400 underline"
        >
          Vazgec, geri don
        </button>
      </div>
    </div>
  )
}
