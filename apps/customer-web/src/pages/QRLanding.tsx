import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../lib/api'
import { useSessionStore } from '../store/session'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorState from '../components/ErrorState'

type State = 'loading' | 'ready' | 'error'

export default function QRLanding() {
  const { qrToken } = useParams<{ qrToken: string }>()
  const navigate = useNavigate()
  const setSession = useSessionStore((s) => s.setSession)
  const { venueName, tableName, sessionId } = useSessionStore()
  const [state, setState] = useState<State>('loading')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!qrToken) return
    const [venueSlug, token] = qrToken.includes(':')
      ? qrToken.split(':')
      : ['demo-restoran', qrToken]

    api.scanQR(venueSlug, token)
      .then((data) => {
        setSession(
          data.table_session.id,
          data.customer_session.anonymous_token,
          data.venue_name,
          data.table_name,
        )
        setState('ready')
      })
      .catch((err) => {
        setError(err.message)
        setState('error')
      })
  }, [qrToken])

  if (state === 'loading') return <LoadingSpinner message="Masa bilgileri yükleniyor..." />
  if (state === 'error') return <ErrorState message={`Masa bulunamadı: ${error}`} />

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <div className="flex-1 flex flex-col items-center justify-center px-6 pb-8">
        <div className="w-16 h-16 rounded-2xl bg-brand-600 flex items-center justify-center mb-6">
          <svg className="w-8 h-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
        </div>

        <h1 className="text-2xl font-bold text-gray-900 mb-1">{venueName}</h1>
        <p className="text-gray-500 mb-10">{tableName}</p>

        <div className="w-full max-w-sm space-y-3">
          <button
            onClick={() => navigate(`/session/${sessionId}/menu`)}
            className="w-full py-4 bg-brand-600 text-white font-bold text-lg rounded-2xl flex items-center justify-center gap-3 active:scale-[0.98] transition-transform"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
            </svg>
            Menüyü Gör
          </button>

          <button
            onClick={() => navigate(`/session/${sessionId}/check`)}
            className="w-full py-4 bg-white border-2 border-gray-200 text-gray-800 font-bold text-lg rounded-2xl flex items-center justify-center gap-3 active:scale-[0.98] transition-transform"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
            </svg>
            Hesabı Öde
          </button>
        </div>
      </div>

      <div className="pb-8 text-center">
        <p className="text-xs text-gray-400">PAYPER ile güvenli ödeme</p>
      </div>
    </div>
  )
}
