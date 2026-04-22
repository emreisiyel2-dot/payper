import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { merchantApi } from '../lib/api'
import { useAuthStore } from '../store/auth'

const fmt = (n: number) =>
  new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(n)

const timeAgo = (iso: string) => {
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000)
  if (diff < 60) return 'Az once'
  if (diff < 3600) return `${Math.floor(diff / 60)} dk once`
  return `${Math.floor(diff / 3600)} saat once`
}

export default function DashboardPage() {
  const { merchant, venueId: venueIdOrNull, logout } = useAuthStore()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const venueId = venueIdOrNull ?? ''

  const { data, isLoading } = useQuery({
    queryKey: ['dashboard', venueId],
    queryFn: () => merchantApi.getDashboard(venueId),
    enabled: !!venueIdOrNull,
    refetchInterval: 10_000,
  })

  const { data: posRequests = [], isLoading: posLoading } = useQuery({
    queryKey: ['pos-requests', venueId],
    queryFn: () => merchantApi.listPosRequests(venueId),
    enabled: !!venueIdOrNull,
    refetchInterval: 5_000,
  })

  const confirmMutation = useMutation({
    mutationFn: (intentId: string) => merchantApi.confirmPos(venueId, intentId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['pos-requests'] }),
  })

  const cancelMutation = useMutation({
    mutationFn: (intentId: string) => merchantApi.cancelPos(venueId, intentId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['pos-requests'] }),
  })

  function handleLogout() { logout(); navigate('/login') }

  if (!venueIdOrNull) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-8">
        <div className="text-center">
          <p className="text-slate-500">Venue ID bulunamadi.</p>
          <p className="text-sm text-slate-400 mt-2">Lutfen tekrar giris yapiniz.</p>
          <button onClick={handleLogout} className="mt-4 px-4 py-2 text-sm bg-slate-200 rounded-lg">Cikis Yap</button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b px-6 py-4 flex items-center justify-between">
        <div>
          <h1 className="font-bold text-slate-900">PAYPER</h1>
          <p className="text-xs text-slate-500">{merchant?.name ?? 'Merchant'}</p>
        </div>
        <button onClick={handleLogout} className="text-sm text-slate-500 hover:text-slate-700">Cikis</button>
      </header>

      <main className="p-6 space-y-8">
        {/* POS Talepleri */}
        <section>
          <h2 className="text-lg font-semibold text-slate-900 mb-3 flex items-center gap-2">
            POS Talepleri
            {posRequests.length > 0 && (
              <span className="text-xs bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">
                {posRequests.length} bekliyor
              </span>
            )}
          </h2>
          {posLoading && <p className="text-slate-400 text-sm">Yukleniyor...</p>}
          {!posLoading && posRequests.length === 0 && (
            <p className="text-slate-400 text-sm">Bekleyen POS talebi yok.</p>
          )}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {posRequests.map((req) => (
              <div key={req.id} className="bg-white rounded-xl border border-amber-200 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900">{fmt(req.amount)}</span>
                  <span className="text-xs text-slate-400">{timeAgo(req.created_at)}</span>
                </div>
                <p className="text-xs text-slate-500">Session: {req.session_id.slice(0, 8)}...</p>
                <div className="flex gap-2">
                  <button
                    onClick={() => confirmMutation.mutate(req.id)}
                    disabled={confirmMutation.isPending || cancelMutation.isPending}
                    className="flex-1 py-2 text-sm font-medium bg-green-600 text-white rounded-lg disabled:opacity-50"
                  >
                    {confirmMutation.isPending ? '...' : 'Onayla'}
                  </button>
                  <button
                    onClick={() => cancelMutation.mutate(req.id)}
                    disabled={confirmMutation.isPending || cancelMutation.isPending}
                    className="flex-1 py-2 text-sm font-medium bg-red-50 text-red-600 rounded-lg border border-red-200 disabled:opacity-50"
                  >
                    {cancelMutation.isPending ? '...' : 'Iptal'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Aktif Masalar */}
        <section>
          <h2 className="text-lg font-semibold text-slate-900 mb-3">
            Aktif Masalar {data && `(${data.active_sessions})`}
          </h2>
          {isLoading && <p className="text-slate-400 text-sm">Yukleniyor...</p>}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data?.sessions.map((s: any) => (
              <Link key={s.id} to={`/sessions/${s.id}`}
                className="bg-white rounded-xl border border-slate-200 p-4 hover:border-indigo-300 transition-colors">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-slate-900">Masa {s.table_id.slice(-4)}</span>
                  <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">Acik</span>
                </div>
                <p className="text-xs text-slate-500 mt-1">Session: {s.id.slice(0, 8)}...</p>
              </Link>
            ))}
            {data?.sessions.length === 0 && (
              <p className="text-slate-400 col-span-3 text-sm">Aktif masa yok.</p>
            )}
          </div>
        </section>
      </main>
    </div>
  )
}
