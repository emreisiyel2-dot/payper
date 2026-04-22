import { Navigate, Route, Routes } from 'react-router-dom'
import QRLanding from './pages/QRLanding'
import MenuPage from './pages/MenuPage'
import CheckPage from './pages/CheckPage'
import PaymentPage from './pages/PaymentPage'
import PaymentResult from './pages/PaymentResult'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/scan" replace />} />
      <Route path="/table/:qrToken" element={<QRLanding />} />
      <Route path="/session/:sessionId/menu" element={<MenuPage />} />
      <Route path="/session/:sessionId/check" element={<CheckPage />} />
      <Route path="/session/:sessionId/payment" element={<PaymentPage />} />
      <Route path="/session/:sessionId/payment/result" element={<PaymentResult />} />
      <Route path="/scan" element={
        <div className="min-h-screen flex items-center justify-center p-8 text-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-800 mb-2">PAYPER</h1>
            <p className="text-gray-500">Masadaki QR kodu okutun</p>
          </div>
        </div>
      } />
    </Routes>
  )
}
