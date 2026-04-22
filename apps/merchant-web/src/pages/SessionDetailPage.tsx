import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { merchantApi } from '../lib/api'

export default function SessionDetailPage() {
  const { sessionId } = useParams<{ sessionId: string }>()

  const { data: session, isLoading } = useQuery({
    queryKey: ['session', sessionId],
    queryFn: () => merchantApi.getSession(sessionId!),
    enabled: !!sessionId,
  })

  async function handleRefresh() {
    await merchantApi.refreshFromPos(sessionId!)
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b px-6 py-4">
        <Link to="/" className="text-indigo-600 text-sm font-medium">← Dashboard</Link>
        <h1 className="font-bold text-slate-900 mt-1">Session Detayı</h1>
        <p className="text-xs text-slate-500">{sessionId}</p>
      </header>
      <main className="p-6 space-y-4">
        {isLoading && <p className="text-slate-500">Yükleniyor...</p>}
        {session && (
          <div className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="flex justify-between items-center">
              <span className="font-medium">Durum: {session.status}</span>
              <button onClick={handleRefresh}
                className="text-sm px-3 py-1.5 bg-indigo-600 text-white rounded-lg">
                POS'tan Güncelle
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
